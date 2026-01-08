"""
Agent Nodes - Node implementations for LangGraph workflow.
Each node is a function that processes the state and returns updates.
"""

from typing import Dict, Any, List
from datetime import datetime, timedelta
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from loguru import logger

from .state import AgentState
from .prompts import (
    INTENT_CLASSIFICATION_PROMPT,
    TRANSACTION_LOGGING_PROMPT,
    TRANSACTION_EXTRACTION_SYSTEM,
    PORTFOLIO_QUERY_PROMPT,
    GENERAL_CHAT_PROMPT,
    format_prompt
)
from .schemas import TransactionExtraction, TransactionConfirmation
from ..services.portfolio_service import PortfolioService
from ..services.market_service import MarketService
from ..services.currency_service import CurrencyService
from ..services.recommendation_service import RecommendationService
from ..services.transaction_service import TransactionService
from ..services.preferences_service import PreferencesService
from ..analytics.performance import PerformanceAnalytics
from ..analytics.diversification import DiversificationAnalytics
from ..analytics.risk import RiskAnalytics
from ..reporting.report_builder import ReportBuilder
from ..visualization.portfolio_charts import PortfolioChartGenerator
from ..visualization.performance_charts import PerformanceChartGenerator
from ..data.database import Database
from config.settings import settings


# Initialize services (singleton pattern)
_db = Database()
_market_service = MarketService()
_currency_service = CurrencyService()
_portfolio_service = PortfolioService(_db, _market_service, _currency_service)
_transaction_service = TransactionService(_db)
_preferences_service = PreferencesService(_db.get_session())
_performance_analytics = PerformanceAnalytics()
_diversification_analytics = DiversificationAnalytics()
_risk_analytics = RiskAnalytics()
_recommendation_service = RecommendationService()
_report_builder = ReportBuilder()
_portfolio_chart_gen = PortfolioChartGenerator()
_performance_chart_gen = PerformanceChartGenerator()

# Initialize LLM
_llm = ChatOpenAI(
    model=settings.LLM_MODEL,
    temperature=settings.LLM_TEMPERATURE,
    api_key=settings.OPENAI_API_KEY
)


# ============================================================================
# Node: Intent Classifier
# ============================================================================

def intent_classifier_node(state: AgentState) -> Dict[str, Any]:
    """
    Classify user intent from the latest message.

    This is the entry node that determines which workflow path to take.

    Context-aware: If there's a pending transaction, route back to log_transaction
    to handle confirmation or additional information.
    """
    logger.info("Node: Intent Classifier")

    try:
        # Check for pending transaction first (context-aware routing)
        pending_transaction = state.get("pending_transaction")
        if pending_transaction is not None:
            logger.info("Pending transaction detected, routing to log_transaction")
            return {
                "user_intent": "log_transaction",
                "next_action": "log_transaction"
            }

        # Get latest user message
        messages = state["messages"]
        if not messages:
            return {"user_intent": "general_chat"}

        latest_message = messages[-1]
        user_message = latest_message.content if hasattr(latest_message, 'content') else str(latest_message)

        # Use LLM to classify intent
        prompt = format_prompt(INTENT_CLASSIFICATION_PROMPT, user_message=user_message)
        response = _llm.invoke([SystemMessage(content=prompt)])

        intent = response.content.strip().lower()

        # Validate intent
        valid_intents = [
            "generate_report", "log_transaction", "query_portfolio",
            "query_position", "market_data", "general_chat"
        ]

        if intent not in valid_intents:
            logger.warning(f"Invalid intent '{intent}', defaulting to general_chat")
            intent = "general_chat"

        logger.success(f"Classified intent: {intent}")

        return {
            "user_intent": intent,
            "next_action": intent
        }

    except Exception as e:
        logger.error(f"Intent classification failed: {e}")
        return {
            "user_intent": "general_chat",
            "next_action": "general_chat",
            "errors": state.get("errors", []) + [f"Intent classification error: {str(e)}"]
        }


# ============================================================================
# Node: Portfolio Fetch
# ============================================================================

def portfolio_fetch_node(state: AgentState) -> Dict[str, Any]:
    """
    Fetch current portfolio summary and positions.
    Used as a prerequisite for analysis and reporting.
    """
    logger.info("Node: Portfolio Fetch")

    try:
        summary = _portfolio_service.get_portfolio_summary()

        logger.success(f"Fetched portfolio: {summary['total_positions']} positions, value=${summary['total_value']:.2f}")

        return {
            "portfolio_summary": summary,
            "positions": summary['positions']
        }

    except Exception as e:
        logger.error(f"Portfolio fetch failed: {e}")
        return {
            "errors": state.get("errors", []) + [f"Portfolio fetch error: {str(e)}"]
        }


# ============================================================================
# Node: Market Data Fetch
# ============================================================================

def market_data_node(state: AgentState) -> Dict[str, Any]:
    """
    Fetch market data for portfolio positions.
    Gets current prices, news, and fundamentals.
    """
    logger.info("Node: Market Data Fetch")

    try:
        positions = state.get("positions", [])
        if not positions:
            logger.warning("No positions to fetch market data for")
            return {"market_data": {}}

        market_data = {}

        # Fetch data for each ticker
        for position in positions:
            ticker = position['ticker']
            logger.info(f"Fetching market data for {ticker}")

            try:
                # Get price
                price_data = _market_service.get_current_price(ticker)
                if price_data:
                    market_data[ticker] = {
                        "price": price_data,
                        "fundamentals": None,
                        "news": []
                    }

                    # Get fundamentals
                    fundamentals = _market_service.get_fundamentals(ticker)
                    if fundamentals:
                        market_data[ticker]["fundamentals"] = fundamentals

                    # TODO: Get recent news (limit to 3 per ticker)
                    # news = _market_service.get_market_news(ticker, limit=3)
                    # if news:
                    #     market_data[ticker]["news"] = news

            except Exception as ticker_error:
                logger.warning(f"Failed to fetch market data for {ticker}: {ticker_error}")
                continue

        logger.success(f"Fetched market data for {len(market_data)} tickers")

        return {"market_data": market_data}

    except Exception as e:
        logger.error(f"Market data fetch failed: {e}")
        return {
            "errors": state.get("errors", []) + [f"Market data error: {str(e)}"]
        }


# ============================================================================
# Node: Performance Analysis
# ============================================================================

def performance_analysis_node(state: AgentState) -> Dict[str, Any]:
    """
    Run performance analytics on the portfolio.
    Calculates returns, CAGR, Sharpe ratio, etc.
    """
    logger.info("Node: Performance Analysis")

    try:
        portfolio_summary = state.get("portfolio_summary")
        if not portfolio_summary:
            logger.warning("No portfolio summary available")
            return {"performance_analysis": None}

        # Basic returns (assuming no realized gains for now - would need transaction history)
        returns_data = _performance_analytics.calculate_returns(
            current_value=portfolio_summary['total_value'],
            total_cost=portfolio_summary['total_cost'],
            realized_gains=0.0  # TODO: Get from transaction history
        )

        # Build performance analysis result
        performance_analysis = {
            "returns": returns_data,
            "total_value": portfolio_summary['total_value'],
            "total_cost": portfolio_summary['total_cost'],
            "total_unrealized_gain": portfolio_summary['total_unrealized_gain'],
            "total_unrealized_gain_percent": portfolio_summary['total_unrealized_gain_percent']
        }

        logger.success("Performance analysis complete")

        return {"performance_analysis": performance_analysis}

    except Exception as e:
        logger.error(f"Performance analysis failed: {e}")
        return {
            "errors": state.get("errors", []) + [f"Performance analysis error: {str(e)}"]
        }


# ============================================================================
# Node: Diversification Analysis
# ============================================================================

def diversification_analysis_node(state: AgentState) -> Dict[str, Any]:
    """
    Analyze portfolio diversification.
    Sectors, asset allocation, concentration risk.
    """
    logger.info("Node: Diversification Analysis")

    try:
        positions = state.get("positions", [])
        if not positions:
            logger.warning("No positions for diversification analysis")
            return {"diversification_analysis": None}

        # Run diversification analysis
        div_analysis = _diversification_analytics.analyze_diversification(positions)

        logger.success("Diversification analysis complete")

        return {"diversification_analysis": div_analysis}

    except Exception as e:
        logger.error(f"Diversification analysis failed: {e}")
        return {
            "errors": state.get("errors", []) + [f"Diversification analysis error: {str(e)}"]
        }


# ============================================================================
# Node: Risk Analysis
# ============================================================================

def risk_analysis_node(state: AgentState) -> Dict[str, Any]:
    """
    Analyze portfolio risk.
    VaR, CVaR, Beta, correlation.
    """
    logger.info("Node: Risk Analysis")

    try:
        # For now, we'll skip actual risk calculation as it requires historical returns
        # This would be implemented with time-series data in a production system

        logger.info("Risk analysis skipped (requires historical returns data)")

        return {
            "risk_analysis": {
                "status": "skipped",
                "reason": "Historical returns data not available in current implementation"
            }
        }

    except Exception as e:
        logger.error(f"Risk analysis failed: {e}")
        return {
            "errors": state.get("errors", []) + [f"Risk analysis error: {str(e)}"]
        }


# ============================================================================
# Node: Recommendation Engine
# ============================================================================

def recommendation_engine_node(state: AgentState) -> Dict[str, Any]:
    """
    Generate buy/sell/hold recommendations using LLM.
    Uses portfolio summary, analysis results, and market news as context.
    """
    logger.info("Node: Recommendation Engine")

    try:
        portfolio_summary = state.get("portfolio_summary", {})
        performance_analysis = state.get("performance_analysis", {})
        diversification_analysis = state.get("diversification_analysis", {})
        risk_analysis = state.get("risk_analysis", {})
        market_data = state.get("market_data", {})

        if not portfolio_summary:
            logger.warning("No portfolio summary available for recommendations")
            return {"recommendations": []}

        # Prepare analysis results
        analysis_results = {
            "performance": performance_analysis,
            "diversification": diversification_analysis,
            "risk": risk_analysis
        }

        # Extract market news from market_data
        market_news = []
        for ticker_data in market_data.values():
            if isinstance(ticker_data, dict) and "news" in ticker_data:
                market_news.extend(ticker_data.get("news", []))

        # Get user's risk tolerance from preferences
        user_strategy = _preferences_service.get_risk_tolerance()

        # Generate recommendations
        logger.info(f"Generating AI-powered recommendations with strategy: {user_strategy}")
        recommendations = _recommendation_service.generate_recommendations(
            portfolio_summary=portfolio_summary,
            analysis_results=analysis_results,
            market_news=market_news[:10],  # Limit to top 10 news items
            user_strategy=user_strategy
        )

        logger.success(f"Generated {len(recommendations)} recommendations")

        return {"recommendations": recommendations}

    except Exception as e:
        logger.error(f"Recommendation generation failed: {e}")
        return {
            "errors": state.get("errors", []) + [f"Recommendation error: {str(e)}"]
        }


# ============================================================================
# Node: Visualization
# ============================================================================

def visualization_node(state: AgentState) -> Dict[str, Any]:
    """
    Generate charts for the portfolio report.
    Creates portfolio composition, sector allocation, and performance charts.
    """
    logger.info("Node: Visualization")

    try:
        portfolio_summary = state.get("portfolio_summary", {})
        positions = portfolio_summary.get("positions", [])

        if not positions:
            logger.warning("No positions to visualize")
            return {"chart_paths": []}

        chart_paths = []

        # Generate portfolio composition chart
        try:
            logger.info("Generating portfolio composition chart...")
            composition_path = _portfolio_chart_gen.create_portfolio_composition_chart(positions)
            chart_paths.append(str(composition_path))
            logger.success(f"Created composition chart: {composition_path.name}")
        except Exception as e:
            logger.warning(f"Failed to create composition chart: {e}")

        # Generate sector allocation chart
        diversification_analysis = state.get("diversification_analysis", {})
        if diversification_analysis and "sector_allocation" in diversification_analysis:
            try:
                logger.info("Generating sector allocation chart...")
                sector_path = _portfolio_chart_gen.create_sector_allocation_chart(
                    diversification_analysis["sector_allocation"]
                )
                chart_paths.append(str(sector_path))
                logger.success(f"Created sector chart: {sector_path.name}")
            except Exception as e:
                logger.warning(f"Failed to create sector chart: {e}")

        # TODO: Add performance chart when historical data is available

        logger.success(f"Generated {len(chart_paths)} charts")

        return {"chart_paths": chart_paths}

    except Exception as e:
        logger.error(f"Visualization failed: {e}")
        return {
            "errors": state.get("errors", []) + [f"Visualization error: {str(e)}"]
        }


# ============================================================================
# Node: Report Assembly
# ============================================================================

def report_assembly_node(state: AgentState) -> Dict[str, Any]:
    """
    Assemble final markdown report with all sections.
    Combines analysis results, recommendations, and charts.
    """
    logger.info("Node: Report Assembly")

    try:
        # Generate the report using ReportBuilder
        logger.info("Assembling portfolio report...")

        report_path = _report_builder.generate_full_report(
            include_charts=bool(state.get("chart_paths", [])),
            include_recommendations=bool(state.get("recommendations", []))
        )

        logger.success(f"Report generated: {report_path}")

        # Add report path to messages
        report_message = AIMessage(
            content=f"Portfolio report generated successfully!\n\n"
                    f"Report saved to: {report_path}\n\n"
                    f"The report includes:\n"
                    f"- Portfolio summary and performance metrics\n"
                    f"- Diversification analysis\n"
                    f"- Risk assessment\n"
                    f"{'- AI-powered recommendations' if state.get('recommendations') else ''}\n"
                    f"{'- Visualization charts' if state.get('chart_paths') else ''}"
        )

        return {
            "messages": [report_message],
            "report_sections": [str(report_path)]
        }

    except Exception as e:
        logger.error(f"Report assembly failed: {e}")
        error_message = AIMessage(
            content=f"Failed to generate report: {str(e)}\n"
                    f"Please check the logs for more details."
        )
        return {
            "messages": [error_message],
            "errors": state.get("errors", []) + [f"Report assembly error: {str(e)}"]
        }


# ============================================================================
# Node: Query Handler
# ============================================================================

def query_handler_node(state: AgentState) -> Dict[str, Any]:
    """
    Handle portfolio queries from the user.
    Uses LLM to answer questions about the portfolio.
    """
    logger.info("Node: Query Handler")

    try:
        messages = state["messages"]
        latest_message = messages[-1]
        user_question = latest_message.content if hasattr(latest_message, 'content') else str(latest_message)

        # Get portfolio context
        portfolio_summary = state.get("portfolio_summary")
        if not portfolio_summary:
            # Fetch it
            summary = _portfolio_service.get_portfolio_summary()
            portfolio_summary = summary

        # Format portfolio context for LLM
        portfolio_context = f"""
Total Portfolio Value: ${portfolio_summary['total_value']:.2f}
Total Cost: ${portfolio_summary['total_cost']:.2f}
Total Unrealized Gain: ${portfolio_summary['total_unrealized_gain']:.2f} ({portfolio_summary['total_unrealized_gain_percent']:.2f}%)
Number of Positions: {portfolio_summary['total_positions']}

Positions:
"""
        for pos in portfolio_summary['positions']:
            portfolio_context += f"- {pos['ticker']}: {pos['quantity']} shares @ ${pos.get('current_price_base_currency', 0):.2f}, Unrealized Gain: {pos.get('unrealized_gain_percent', 0):.2f}%\n"

        # Use LLM to answer question
        prompt = format_prompt(
            PORTFOLIO_QUERY_PROMPT,
            user_question=user_question,
            portfolio_context=portfolio_context
        )

        response = _llm.invoke([SystemMessage(content=prompt)])
        answer = response.content

        # Add AI response to messages
        new_messages = [AIMessage(content=answer)]

        logger.success("Query answered")

        return {
            "messages": new_messages,
            "next_action": "end"
        }

    except Exception as e:
        logger.error(f"Query handling failed: {e}")
        error_message = f"Sorry, I encountered an error while processing your question: {str(e)}"
        return {
            "messages": [AIMessage(content=error_message)],
            "errors": state.get("errors", []) + [f"Query handler error: {str(e)}"],
            "next_action": "end"
        }


# ============================================================================
# Node: Conversation Handler
# ============================================================================

def conversation_node(state: AgentState) -> Dict[str, Any]:
    """
    Handle general conversation and help requests.
    """
    logger.info("Node: Conversation Handler")

    try:
        messages = state["messages"]
        latest_message = messages[-1]
        user_message = latest_message.content if hasattr(latest_message, 'content') else str(latest_message)

        # Use LLM for general chat
        prompt = format_prompt(GENERAL_CHAT_PROMPT, user_message=user_message)
        response = _llm.invoke([SystemMessage(content=prompt)])
        answer = response.content

        # Add AI response to messages
        new_messages = [AIMessage(content=answer)]

        logger.success("Conversation handled")

        return {
            "messages": new_messages,
            "next_action": "end"
        }

    except Exception as e:
        logger.error(f"Conversation handling failed: {e}")
        error_message = "I'm having trouble processing that. Can you please rephrase or ask me something else?"
        return {
            "messages": [AIMessage(content=error_message)],
            "errors": state.get("errors", []) + [f"Conversation error: {str(e)}"],
            "next_action": "end"
        }


# ============================================================================
# Node: Transaction Logger
# ============================================================================

def transaction_logger_node(state: AgentState) -> Dict[str, Any]:
    """
    Handle multi-turn transaction logging conversation.
    Uses structured extraction with LLM function calling.

    Flow:
    1. Extract transaction data from user message
    2. Merge with pending transaction (if exists)
    3. If incomplete, ask for missing fields
    4. If complete, show confirmation and ask user to confirm
    5. If confirmed, save to database
    """
    logger.info("Node: Transaction Logger")

    try:
        messages = state["messages"]
        latest_message = messages[-1]
        user_message = latest_message.content if hasattr(latest_message, 'content') else str(latest_message)

        # Get pending transaction from state
        pending_transaction = state.get("pending_transaction")
        transaction_confirmed = state.get("transaction_confirmed", False)

        # Check if this is a confirmation response (only if transaction is complete)
        is_complete = pending_transaction.get("is_complete", False) if pending_transaction else False

        if pending_transaction and not transaction_confirmed and is_complete:
            # Transaction is complete, parse user response as confirmation
            try:
                llm_with_structure = _llm.with_structured_output(TransactionConfirmation)
                confirmation = llm_with_structure.invoke([
                    SystemMessage(content="Parse the user's response as a yes/no confirmation."),
                    HumanMessage(content=user_message)
                ])

                if confirmation.confirmed:
                    # Save transaction to database
                    try:
                        # Convert pending_transaction dict to TransactionExtraction
                        extraction = TransactionExtraction(**pending_transaction)
                        txn_dict = extraction.to_transaction_dict()

                        # Save via TransactionService
                        transaction_id = _transaction_service.add_transaction(**txn_dict)

                        logger.info(f"Transaction saved: ID {transaction_id}")

                        ai_response = f"[OK] Transaction saved successfully!\n\nTransaction details:\n"
                        for key, value in extraction.to_display_dict().items():
                            ai_response += f"  - {key}: {value}\n"

                        # Clear pending transaction
                        return {
                            "messages": [AIMessage(content=ai_response)],
                            "pending_transaction": None,
                            "transaction_confirmed": False,
                            "next_action": "end"
                        }

                    except Exception as save_error:
                        logger.error(f"Failed to save transaction: {save_error}")
                        return {
                            "messages": [AIMessage(content=f"Sorry, I couldn't save the transaction: {str(save_error)}")],
                            "errors": state.get("errors", []) + [f"Transaction save error: {str(save_error)}"],
                            "next_action": "end"
                        }

                else:
                    # User declined or wants modifications
                    if confirmation.modifications:
                        ai_response = f"No problem! What would you like to change?\n\n{confirmation.modifications}"
                    else:
                        ai_response = "No problem! What would you like to change?"

                    return {
                        "messages": [AIMessage(content=ai_response)],
                        "transaction_confirmed": False,
                        "next_action": "end"
                    }

            except Exception as conf_error:
                logger.warning(f"Confirmation parsing failed, treating as new extraction: {conf_error}")
                # Fall through to extraction logic

        # Extract transaction data using structured output
        llm_with_structure = _llm.with_structured_output(TransactionExtraction)

        extraction_prompt = format_prompt(
            TRANSACTION_EXTRACTION_SYSTEM,
            user_message=user_message,
            current_date=datetime.now().strftime("%Y-%m-%d")
        )

        new_extraction = llm_with_structure.invoke([
            SystemMessage(content=extraction_prompt),
            HumanMessage(content=user_message)
        ])

        # Merge with pending transaction if exists
        if pending_transaction:
            # Convert dict back to TransactionExtraction
            old_extraction = TransactionExtraction(**pending_transaction)
            merged_extraction = old_extraction.merge(new_extraction)
        else:
            merged_extraction = new_extraction

        # Update completeness
        merged_extraction.update_completeness()

        # Check if complete
        if merged_extraction.is_complete:
            # Show confirmation
            display = merged_extraction.to_display_dict()

            ai_response = "Perfect! Here's what I have:\n\n"
            for key, value in display.items():
                if key not in ["Exchange"]:  # Skip auto-detect fields
                    ai_response += f"  • {key}: {value}\n"

            ai_response += "\nIs this correct? (yes/no)"

            # Store in state for confirmation
            return {
                "messages": [AIMessage(content=ai_response)],
                "pending_transaction": merged_extraction.model_dump(),
                "transaction_confirmed": False,
                "next_action": "end"
            }

        else:
            # Ask for missing fields (one at a time)
            missing = merged_extraction.missing_fields

            # Create conversational prompt for missing field
            field_prompts = {
                "ticker": "Which stock ticker symbol? (e.g., AAPL, MSFT, GOOGL)",
                "transaction_type": "Was this a BUY or SELL?",
                "quantity": "How many shares?",
                "price": "What was the price per share?",
                "transaction_date": "When did this transaction occur? (e.g., yesterday, Jan 3, 2026-01-03)"
            }

            # Ask for first missing field
            first_missing = missing[0]

            # Build response showing what we have so far
            ai_response = "Got it! "
            if merged_extraction.ticker:
                ai_response += f"Recording transaction for {merged_extraction.ticker}. "

            ai_response += f"\n\n{field_prompts.get(first_missing, f'What is the {first_missing}?')}"

            # Store in state
            return {
                "messages": [AIMessage(content=ai_response)],
                "pending_transaction": merged_extraction.model_dump(),
                "transaction_confirmed": False,
                "next_action": "end"
            }

    except Exception as e:
        logger.error(f"Transaction logging failed: {e}")
        import traceback
        traceback.print_exc()

        error_message = "Sorry, I encountered an error while logging the transaction. Please try again."
        return {
            "messages": [AIMessage(content=error_message)],
            "errors": state.get("errors", []) + [f"Transaction logger error: {str(e)}"],
            "pending_transaction": None,
            "transaction_confirmed": False,
            "next_action": "end"
        }


# Export all node functions
__all__ = [
    'intent_classifier_node',
    'portfolio_fetch_node',
    'market_data_node',
    'performance_analysis_node',
    'diversification_analysis_node',
    'risk_analysis_node',
    'query_handler_node',
    'conversation_node',
    'transaction_logger_node'
]
