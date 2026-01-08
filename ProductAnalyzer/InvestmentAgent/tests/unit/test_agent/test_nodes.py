"""
Unit tests for LangGraph agent nodes.
Tests each node in isolation with comprehensive mocking of all dependencies.
All LLM calls, database access, and external services are mocked.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from src.agent.nodes import (
    intent_classifier_node,
    portfolio_fetch_node,
    market_data_node,
    performance_analysis_node,
    diversification_analysis_node,
    risk_analysis_node,
    query_handler_node,
    conversation_node,
    transaction_logger_node
)
from src.agent.state import create_initial_state


@pytest.mark.unit
class TestIntentClassifierNode:
    """Test intent classification node with mocked LLM."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM for deterministic responses."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    def test_intent_classifier_generate_report(self, mock_llm):
        """Test classification of report generation intent."""
        # Mock LLM response
        mock_llm.invoke.return_value = AIMessage(content="generate_report")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="Generate a portfolio report")]

        result = intent_classifier_node(state)

        assert result["user_intent"] == "generate_report"
        assert result["next_action"] == "generate_report"
        mock_llm.invoke.assert_called_once()

    def test_intent_classifier_log_transaction(self, mock_llm):
        """Test classification of transaction logging intent."""
        mock_llm.invoke.return_value = AIMessage(content="log_transaction")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="I bought 10 shares of AAPL")]

        result = intent_classifier_node(state)

        assert result["user_intent"] == "log_transaction"
        assert result["next_action"] == "log_transaction"

    def test_intent_classifier_query_portfolio(self, mock_llm):
        """Test classification of portfolio query intent."""
        mock_llm.invoke.return_value = AIMessage(content="query_portfolio")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="What's my portfolio value?")]

        result = intent_classifier_node(state)

        assert result["user_intent"] == "query_portfolio"
        assert result["next_action"] == "query_portfolio"

    def test_intent_classifier_query_position(self, mock_llm):
        """Test classification of position query intent."""
        mock_llm.invoke.return_value = AIMessage(content="query_position")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="Tell me about my AAPL position")]

        result = intent_classifier_node(state)

        assert result["user_intent"] == "query_position"
        assert result["next_action"] == "query_position"

    def test_intent_classifier_market_data(self, mock_llm):
        """Test classification of market data intent."""
        mock_llm.invoke.return_value = AIMessage(content="market_data")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="What's the current price of AAPL?")]

        result = intent_classifier_node(state)

        assert result["user_intent"] == "market_data"
        assert result["next_action"] == "market_data"

    def test_intent_classifier_general_chat(self, mock_llm):
        """Test classification of general chat intent."""
        mock_llm.invoke.return_value = AIMessage(content="general_chat")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="Hello, how are you?")]

        result = intent_classifier_node(state)

        assert result["user_intent"] == "general_chat"
        assert result["next_action"] == "general_chat"

    def test_intent_classifier_invalid_intent_defaults_to_chat(self, mock_llm):
        """Test that invalid intent defaults to general_chat."""
        mock_llm.invoke.return_value = AIMessage(content="invalid_intent")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="Some message")]

        result = intent_classifier_node(state)

        assert result["user_intent"] == "general_chat"
        assert result["next_action"] == "general_chat"

    def test_intent_classifier_empty_messages(self, mock_llm):
        """Test intent classification with no messages."""
        state = create_initial_state()
        state["messages"] = []

        result = intent_classifier_node(state)

        assert result["user_intent"] == "general_chat"
        # LLM should not be called for empty messages
        mock_llm.invoke.assert_not_called()

    def test_intent_classifier_llm_error_handling(self, mock_llm):
        """Test error handling when LLM fails."""
        mock_llm.invoke.side_effect = Exception("LLM API error")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="Test message")]

        result = intent_classifier_node(state)

        # Should default to general_chat on error
        assert result["user_intent"] == "general_chat"
        assert result["next_action"] == "general_chat"
        assert len(result["errors"]) > 0
        assert "Intent classification error" in result["errors"][0]


@pytest.mark.unit
class TestPortfolioFetchNode:
    """Test portfolio fetch node with mocked services."""

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.agent.nodes._portfolio_service') as mock:
            yield mock

    def test_portfolio_fetch_success(self, mock_portfolio_service):
        """Test successful portfolio fetch."""
        # Mock portfolio summary
        mock_summary = {
            "total_value": 15000.00,
            "total_cost": 10000.00,
            "total_return": 5000.00,
            "total_return_percent": 50.0,
            "total_positions": 3,
            "positions": [
                {"ticker": "AAPL", "quantity": 10.0, "current_value_base_currency": 1755.00},
                {"ticker": "MSFT", "quantity": 5.0, "current_value_base_currency": 2100.00},
                {"ticker": "VTI", "quantity": 15.0, "current_value_base_currency": 3300.00}
            ]
        }

        mock_portfolio_service.get_portfolio_summary.return_value = mock_summary

        state = create_initial_state()
        result = portfolio_fetch_node(state)

        assert result["portfolio_summary"] is not None
        assert result["portfolio_summary"]["total_value"] == 15000.00
        assert result["portfolio_summary"]["total_positions"] == 3
        assert len(result["positions"]) == 3
        assert result["positions"][0]["ticker"] == "AAPL"

        mock_portfolio_service.get_portfolio_summary.assert_called_once()

    def test_portfolio_fetch_empty_portfolio(self, mock_portfolio_service):
        """Test fetching empty portfolio."""
        mock_summary = {
            "total_value": 0.0,
            "total_cost": 0.0,
            "total_return": 0.0,
            "total_return_percent": 0.0,
            "total_positions": 0,
            "positions": []
        }

        mock_portfolio_service.get_portfolio_summary.return_value = mock_summary

        state = create_initial_state()
        result = portfolio_fetch_node(state)

        assert result["portfolio_summary"]["total_positions"] == 0
        assert len(result["positions"]) == 0

    def test_portfolio_fetch_service_error(self, mock_portfolio_service):
        """Test error handling when portfolio service fails."""
        mock_portfolio_service.get_portfolio_summary.side_effect = Exception("Database connection failed")

        state = create_initial_state()
        result = portfolio_fetch_node(state)

        assert "errors" in result
        assert len(result["errors"]) > 0
        assert "Portfolio fetch error" in result["errors"][0]
        assert "Database connection failed" in result["errors"][0]


@pytest.mark.unit
class TestMarketDataNode:
    """Test market data fetch node with mocked services."""

    @pytest.fixture
    def mock_market_service(self):
        """Mock MarketService."""
        with patch('src.agent.nodes._market_service') as mock:
            yield mock

    def test_market_data_fetch_success(self, mock_market_service):
        """Test successful market data fetch for multiple positions."""
        # Mock market service responses
        def mock_get_price(ticker):
            prices = {
                "AAPL": {"price": 175.50, "currency": "USD"},
                "MSFT": {"price": 420.00, "currency": "USD"}
            }
            return prices.get(ticker)

        def mock_get_fundamentals(ticker):
            fundamentals = {
                "AAPL": {"pe_ratio": 28.5, "market_cap": 2800000000000},
                "MSFT": {"pe_ratio": 35.0, "market_cap": 3100000000000}
            }
            return fundamentals.get(ticker)

        def mock_get_news(ticker, limit=3):
            return [{"title": f"News about {ticker}", "date": "2024-12-15"}]

        mock_market_service.get_stock_price.side_effect = mock_get_price
        mock_market_service.get_stock_fundamentals.side_effect = mock_get_fundamentals
        mock_market_service.get_market_news.side_effect = mock_get_news

        state = create_initial_state()
        state["positions"] = [
            {"ticker": "AAPL", "quantity": 10.0},
            {"ticker": "MSFT", "quantity": 5.0}
        ]

        result = market_data_node(state)

        assert "market_data" in result
        assert "AAPL" in result["market_data"]
        assert "MSFT" in result["market_data"]

        # Verify AAPL data
        assert result["market_data"]["AAPL"]["price"]["price"] == 175.50
        assert result["market_data"]["AAPL"]["fundamentals"]["pe_ratio"] == 28.5
        assert len(result["market_data"]["AAPL"]["news"]) == 1

        # Verify MSFT data
        assert result["market_data"]["MSFT"]["price"]["price"] == 420.00
        assert result["market_data"]["MSFT"]["fundamentals"]["pe_ratio"] == 35.0

    def test_market_data_no_positions(self, mock_market_service):
        """Test market data node with no positions."""
        state = create_initial_state()
        state["positions"] = []

        result = market_data_node(state)

        assert result["market_data"] == {}
        mock_market_service.get_stock_price.assert_not_called()

    def test_market_data_partial_failure(self, mock_market_service):
        """Test market data fetch when some tickers fail."""
        def mock_get_price(ticker):
            if ticker == "AAPL":
                return {"price": 175.50, "currency": "USD"}
            else:
                raise Exception("API timeout")

        mock_market_service.get_stock_price.side_effect = mock_get_price

        state = create_initial_state()
        state["positions"] = [
            {"ticker": "AAPL", "quantity": 10.0},
            {"ticker": "INVALID", "quantity": 5.0}
        ]

        result = market_data_node(state)

        # AAPL should succeed, INVALID should be skipped
        assert "AAPL" in result["market_data"]
        assert "INVALID" not in result["market_data"]
        assert len(result["market_data"]) == 1

    def test_market_data_complete_failure(self, mock_market_service):
        """Test market data node when all requests fail."""
        mock_market_service.get_stock_price.side_effect = Exception("API completely down")

        state = create_initial_state()
        state["positions"] = [
            {"ticker": "AAPL", "quantity": 10.0}
        ]

        result = market_data_node(state)

        # Should return empty market data but not error out the whole node
        assert result["market_data"] == {}


@pytest.mark.unit
class TestPerformanceAnalysisNode:
    """Test performance analysis node with mocked analytics."""

    @pytest.fixture
    def mock_performance_analytics(self):
        """Mock PerformanceAnalytics."""
        with patch('src.agent.nodes._performance_analytics') as mock:
            yield mock

    def test_performance_analysis_success(self, mock_performance_analytics):
        """Test successful performance analysis."""
        # Mock calculate_returns
        mock_returns = {
            "total_return": 5000.00,
            "total_return_percent": 50.0,
            "unrealized_return": 5000.00,
            "unrealized_return_percent": 50.0
        }
        mock_performance_analytics.calculate_returns.return_value = mock_returns

        state = create_initial_state()
        state["portfolio_summary"] = {
            "total_value": 15000.00,
            "total_cost": 10000.00,
            "total_return": 5000.00,
            "total_return_percent": 50.0
        }

        result = performance_analysis_node(state)

        assert result["performance_analysis"] is not None
        assert result["performance_analysis"]["returns"]["total_return"] == 5000.00
        assert result["performance_analysis"]["total_value"] == 15000.00
        assert result["performance_analysis"]["total_return_percent"] == 50.0

        mock_performance_analytics.calculate_returns.assert_called_once_with(15000.00, 10000.00)

    def test_performance_analysis_no_portfolio_summary(self, mock_performance_analytics):
        """Test performance analysis with no portfolio summary."""
        state = create_initial_state()
        state["portfolio_summary"] = None

        result = performance_analysis_node(state)

        assert result["performance_analysis"] is None
        mock_performance_analytics.calculate_returns.assert_not_called()

    def test_performance_analysis_error_handling(self, mock_performance_analytics):
        """Test error handling in performance analysis."""
        mock_performance_analytics.calculate_returns.side_effect = Exception("Calculation error")

        state = create_initial_state()
        state["portfolio_summary"] = {
            "total_value": 15000.00,
            "total_cost": 10000.00
        }

        result = performance_analysis_node(state)

        assert "errors" in result
        assert len(result["errors"]) > 0
        assert "Performance analysis error" in result["errors"][0]


@pytest.mark.unit
class TestDiversificationAnalysisNode:
    """Test diversification analysis node with mocked analytics."""

    @pytest.fixture
    def mock_diversification_analytics(self):
        """Mock DiversificationAnalytics."""
        with patch('src.agent.nodes._diversification_analytics') as mock:
            yield mock

    def test_diversification_analysis_success(self, mock_diversification_analytics):
        """Test successful diversification analysis."""
        # Mock analysis result
        mock_analysis = {
            "sector": {
                "allocation": {"Technology": 60.0, "Financials": 40.0},
                "diversity_score": 75.0
            },
            "asset_class": {
                "allocation": {"STOCK": 70.0, "ETF": 30.0}
            },
            "overall_diversity_score": 72.5
        }
        mock_diversification_analytics.analyze_diversification.return_value = mock_analysis

        state = create_initial_state()
        state["positions"] = [
            {"ticker": "AAPL", "sector": "Technology"},
            {"ticker": "JPM", "sector": "Financials"}
        ]

        result = diversification_analysis_node(state)

        assert result["diversification_analysis"] is not None
        assert result["diversification_analysis"]["overall_diversity_score"] == 72.5
        assert result["diversification_analysis"]["sector"]["allocation"]["Technology"] == 60.0

        mock_diversification_analytics.analyze_diversification.assert_called_once()

    def test_diversification_analysis_no_positions(self, mock_diversification_analytics):
        """Test diversification analysis with no positions."""
        state = create_initial_state()
        state["positions"] = []

        result = diversification_analysis_node(state)

        assert result["diversification_analysis"] is None
        mock_diversification_analytics.analyze_diversification.assert_not_called()

    def test_diversification_analysis_error_handling(self, mock_diversification_analytics):
        """Test error handling in diversification analysis."""
        mock_diversification_analytics.analyze_diversification.side_effect = Exception("Analysis error")

        state = create_initial_state()
        state["positions"] = [{"ticker": "AAPL"}]

        result = diversification_analysis_node(state)

        assert "errors" in result
        assert len(result["errors"]) > 0
        assert "Diversification analysis error" in result["errors"][0]


@pytest.mark.unit
class TestRiskAnalysisNode:
    """Test risk analysis node."""

    def test_risk_analysis_skipped(self):
        """Test that risk analysis is currently skipped (requires historical data)."""
        state = create_initial_state()

        result = risk_analysis_node(state)

        assert result["risk_analysis"]["status"] == "skipped"
        assert "Historical returns data not available" in result["risk_analysis"]["reason"]


@pytest.mark.unit
class TestQueryHandlerNode:
    """Test query handler node with mocked LLM and services."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM for query responses."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.agent.nodes._portfolio_service') as mock:
            yield mock

    def test_query_handler_with_existing_portfolio_summary(self, mock_llm, mock_portfolio_service):
        """Test query handling when portfolio summary already in state."""
        mock_llm.invoke.return_value = AIMessage(content="Your portfolio is worth $15,000 with a return of 50%.")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="What's my portfolio value?")]
        state["portfolio_summary"] = {
            "total_value": 15000.00,
            "total_cost": 10000.00,
            "total_return": 5000.00,
            "total_return_percent": 50.0,
            "total_positions": 3,
            "positions": [
                {"ticker": "AAPL", "quantity": 10.0, "current_price": 175.50, "return_percent": 25.0}
            ]
        }

        result = query_handler_node(state)

        # Verify AI response was added to messages
        assert len(result["messages"]) == 1
        assert isinstance(result["messages"][0], AIMessage)
        assert "$15,000" in result["messages"][0].content

        # Should not fetch portfolio if already in state
        mock_portfolio_service.get_portfolio_summary.assert_not_called()

        # Verify next_action is set to end
        assert result["next_action"] == "end"

    def test_query_handler_fetches_portfolio_if_missing(self, mock_llm, mock_portfolio_service):
        """Test query handling when portfolio summary needs to be fetched."""
        mock_llm.invoke.return_value = AIMessage(content="Your portfolio has 2 positions.")

        mock_portfolio_service.get_portfolio_summary.return_value = {
            "total_value": 10000.00,
            "total_cost": 8000.00,
            "total_return": 2000.00,
            "total_return_percent": 25.0,
            "total_positions": 2,
            "positions": []
        }

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="How many positions do I have?")]
        # No portfolio_summary in state

        result = query_handler_node(state)

        # Should have fetched portfolio
        mock_portfolio_service.get_portfolio_summary.assert_called_once()

        # Should have generated response
        assert len(result["messages"]) == 1
        assert isinstance(result["messages"][0], AIMessage)

    def test_query_handler_error_handling(self, mock_llm, mock_portfolio_service):
        """Test error handling in query handler."""
        mock_portfolio_service.get_portfolio_summary.side_effect = Exception("Service error")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="What's my total return?")]

        result = query_handler_node(state)

        # Should return error message
        assert len(result["messages"]) == 1
        assert "error" in result["messages"][0].content.lower()
        assert len(result["errors"]) > 0
        assert result["next_action"] == "end"


@pytest.mark.unit
class TestConversationNode:
    """Test general conversation node with mocked LLM."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM for conversation responses."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    def test_conversation_greeting(self, mock_llm):
        """Test conversation handling for greetings."""
        mock_llm.invoke.return_value = AIMessage(content="Hello! I'm your portfolio assistant. How can I help you today?")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="Hello!")]

        result = conversation_node(state)

        assert len(result["messages"]) == 1
        assert isinstance(result["messages"][0], AIMessage)
        assert "portfolio assistant" in result["messages"][0].content.lower()
        assert result["next_action"] == "end"

    def test_conversation_help_request(self, mock_llm):
        """Test conversation handling for help requests."""
        mock_llm.invoke.return_value = AIMessage(content="I can help you analyze your portfolio, log transactions, and answer questions about your investments.")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="What can you do?")]

        result = conversation_node(state)

        assert len(result["messages"]) == 1
        assert "portfolio" in result["messages"][0].content.lower() or "transaction" in result["messages"][0].content.lower()

    def test_conversation_error_handling(self, mock_llm):
        """Test error handling in conversation node."""
        mock_llm.invoke.side_effect = Exception("LLM error")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="Test message")]

        result = conversation_node(state)

        # Should return error message
        assert len(result["messages"]) == 1
        assert "trouble" in result["messages"][0].content.lower()
        assert len(result["errors"]) > 0
        assert result["next_action"] == "end"


@pytest.mark.unit
class TestTransactionLoggerNode:
    """Test transaction logger node with mocked LLM."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM for transaction logging responses."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    def test_transaction_logger_initial_request(self, mock_llm):
        """Test transaction logging initial request."""
        mock_llm.invoke.return_value = AIMessage(content="I can help you log that transaction. How many shares did you buy?")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="I bought AAPL stock")]
        state["pending_transaction"] = {}

        result = transaction_logger_node(state)

        assert len(result["messages"]) == 1
        assert isinstance(result["messages"][0], AIMessage)
        assert result["next_action"] == "end"

    def test_transaction_logger_continuing_conversation(self, mock_llm):
        """Test transaction logging with partial transaction data."""
        mock_llm.invoke.return_value = AIMessage(content="Great! What price did you pay per share?")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="10 shares")]
        state["pending_transaction"] = {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 10.0
        }

        result = transaction_logger_node(state)

        assert len(result["messages"]) == 1
        assert isinstance(result["messages"][0], AIMessage)

    def test_transaction_logger_error_handling(self, mock_llm):
        """Test error handling in transaction logger."""
        mock_llm.invoke.side_effect = Exception("LLM error")

        state = create_initial_state()
        state["messages"] = [HumanMessage(content="Buy AAPL")]

        result = transaction_logger_node(state)

        # Should return error message
        assert len(result["messages"]) == 1
        assert "error" in result["messages"][0].content.lower()
        assert len(result["errors"]) > 0
        assert result["next_action"] == "end"
