"""
Agent State Schema - Defines the state structure for LangGraph workflow.
This state is passed between all nodes in the agent graph.
"""

from typing import TypedDict, Annotated, Sequence, Optional, List, Dict, Any
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    State schema for the Investment Agent LangGraph workflow.

    This state object is passed between all nodes and maintains context
    throughout the conversation and workflow execution.
    """

    # Conversation Messages
    messages: Annotated[Sequence[BaseMessage], add_messages]
    """
    Conversation history with automatic message accumulation.
    Uses LangGraph's add_messages reducer to append new messages.
    """

    # User Intent Classification
    user_intent: Optional[str]
    """
    Classified user intent. Possible values:
    - "generate_report": User wants full portfolio analysis report
    - "log_transaction": User wants to add/edit/delete transactions
    - "query_portfolio": User asking questions about portfolio
    - "query_position": User asking about specific position
    - "market_data": User requesting market information
    - "general_chat": General conversation or help request
    """

    # Transaction Logging State (Multi-turn)
    pending_transaction: Optional[Dict[str, Any]]
    """
    Stores partial transaction data during multi-turn conversation.
    Example: {'ticker': 'AAPL', 'type': 'BUY', 'quantity': 10}
    Used when agent collects transaction details through multiple questions.
    """

    transaction_confirmed: bool
    """
    Whether the user has confirmed the pending transaction.
    Set to True after user confirms, triggering database save.
    """

    # Portfolio Data
    portfolio_summary: Optional[Dict[str, Any]]
    """
    Current portfolio summary from PortfolioService.
    Includes: total_value, total_cost, positions, return_percent, etc.
    """

    positions: Optional[List[Dict[str, Any]]]
    """
    List of current positions with enriched data.
    Each position includes market data, fundamentals, and analytics.
    """

    # Market Data
    market_data: Optional[Dict[str, Any]]
    """
    Real-time market data for relevant tickers.
    Includes: prices, news, fundamentals, historical data.
    """

    # Analytics Results
    performance_analysis: Optional[Dict[str, Any]]
    """
    Results from PerformanceAnalytics module.
    Includes: returns, CAGR, Sharpe ratio, max drawdown, etc.
    """

    diversification_analysis: Optional[Dict[str, Any]]
    """
    Results from DiversificationAnalytics module.
    Includes: sector allocation, geographic distribution, concentration risk.
    """

    risk_analysis: Optional[Dict[str, Any]]
    """
    Results from RiskAnalytics module.
    Includes: Beta, VaR, CVaR, correlation matrix, stress scenarios.
    """

    benchmarking_analysis: Optional[Dict[str, Any]]
    """
    Results from BenchmarkingAnalytics module.
    Includes: comparison to S&P 500, FTSE 100, etc.
    """

    # LLM-Generated Recommendations
    recommendations: Optional[List[Dict[str, Any]]]
    """
    LLM-generated buy/sell/hold recommendations.
    Each recommendation includes: ticker, action, reasoning, confidence.
    """

    # Report Generation
    report_sections: List[str]
    """
    List of generated Markdown sections for the report.
    Each section is a string of Markdown text.
    """

    chart_paths: List[str]
    """
    List of file paths to generated PNG charts.
    Used for embedding in Markdown reports.
    """

    # Error Handling
    errors: List[str]
    """
    List of errors encountered during workflow execution.
    Used for debugging and user feedback.
    """

    # Workflow Control
    next_action: Optional[str]
    """
    Determines the next node to execute.
    Used by conditional edges for routing.
    Possible values: "report", "transaction", "query", "chat", "end"
    """

    # Additional Context
    query_results: Optional[Dict[str, Any]]
    """
    Results from RAG queries or portfolio lookups.
    Used when user asks questions about portfolio history.
    """

    conversation_context: Optional[str]
    """
    Summary of conversation context for LLM.
    Helps maintain coherent multi-turn conversations.
    """


# Helper function to create initial state
def create_initial_state() -> AgentState:
    """
    Create a new AgentState with default values.

    Returns:
        AgentState with empty/default values
    """
    return AgentState(
        messages=[],
        user_intent=None,
        pending_transaction=None,
        transaction_confirmed=False,
        portfolio_summary=None,
        positions=None,
        market_data=None,
        performance_analysis=None,
        diversification_analysis=None,
        risk_analysis=None,
        benchmarking_analysis=None,
        recommendations=None,
        report_sections=[],
        chart_paths=[],
        errors=[],
        next_action=None,
        query_results=None,
        conversation_context=None
    )
