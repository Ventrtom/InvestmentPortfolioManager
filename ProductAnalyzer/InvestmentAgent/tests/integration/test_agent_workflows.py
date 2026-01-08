"""
Integration tests for complete agent workflows.

Tests end-to-end agent execution:
- Query portfolio workflow
- Log transaction workflow (multi-turn)
- Generate report workflow (partial)
- Conversation memory persistence
- Error handling in workflows
"""

import pytest
from unittest.mock import patch, Mock
from langchain_core.messages import HumanMessage, AIMessage

from src.agent.graph import create_agent_graph
from src.agent.state import create_initial_state
from langgraph.checkpoint.memory import MemorySaver


@pytest.mark.integration
class TestQueryPortfolioWorkflow:
    """Test query_portfolio intent workflow end-to-end."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM for workflow."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.agent.nodes._portfolio_service') as mock:
            yield mock

    @pytest.fixture
    def graph(self):
        """Create agent graph without memory."""
        return create_agent_graph(checkpointer=None)

    def test_query_portfolio_value(self, graph, mock_llm, mock_portfolio_service):
        """Test: 'What's my portfolio value?' workflow."""
        # Setup mocks
        mock_llm.invoke.side_effect = [
            AIMessage(content="query_portfolio"),  # Intent classification
            AIMessage(content="Your portfolio is currently valued at $15,000.")  # Query response
        ]

        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_value': 15000.00,
            'total_cost': 10000.00,
            'total_unrealized_gain': 5000.00,
            'total_positions': 3,
            'positions': [
                {'ticker': 'AAPL', 'quantity': 10.0, 'current_value_base_currency': 5000.00},
                {'ticker': 'MSFT', 'quantity': 5.0, 'current_value_base_currency': 5000.00},
                {'ticker': 'VTI', 'quantity': 15.0, 'current_value_base_currency': 5000.00}
            ]
        }

        # Invoke workflow
        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="What's my portfolio value?")]

        result = graph.invoke(initial_state)

        # Verify workflow execution
        assert result["user_intent"] == "query_portfolio"
        assert result["portfolio_summary"] is not None
        assert result["next_action"] == "end"
        assert len(result["errors"]) == 0

        # Verify LLM was called
        assert mock_llm.invoke.call_count >= 2

    def test_query_specific_position(self, graph, mock_llm, mock_portfolio_service):
        """Test: 'How much AAPL do I have?' workflow."""
        mock_llm.invoke.side_effect = [
            AIMessage(content="query_portfolio"),
            AIMessage(content="You currently hold 10 shares of AAPL worth $1,755.")
        ]

        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_positions': 1,
            'positions': [
                {'ticker': 'AAPL', 'quantity': 10.0, 'current_value_base_currency': 1755.00}
            ]
        }

        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="How much AAPL do I have?")]

        result = graph.invoke(initial_state)

        assert result["user_intent"] == "query_portfolio"
        assert result["next_action"] == "end"

    def test_query_empty_portfolio(self, graph, mock_llm, mock_portfolio_service):
        """Test: Query with no positions."""
        mock_llm.invoke.side_effect = [
            AIMessage(content="query_portfolio"),
            AIMessage(content="You don't have any positions in your portfolio yet.")
        ]

        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_positions': 0,
            'total_value': 0.0,
            'positions': []
        }

        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="What's in my portfolio?")]

        result = graph.invoke(initial_state)

        assert result["user_intent"] == "query_portfolio"
        assert result["portfolio_summary"]["total_positions"] == 0


@pytest.mark.integration
class TestLogTransactionWorkflow:
    """Test log_transaction multi-turn workflow."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM for workflow."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    @pytest.fixture
    def mock_transaction_service(self):
        """Mock TransactionService."""
        with patch('src.agent.nodes._transaction_service') as mock:
            yield mock

    @pytest.fixture
    def graph(self):
        """Create agent graph."""
        return create_agent_graph(checkpointer=None)

    def test_log_transaction_complete_info(self, graph, mock_llm, mock_transaction_service):
        """Test: User provides complete transaction info in one message."""
        mock_llm.invoke.side_effect = [
            AIMessage(content="log_transaction"),  # Intent
            AIMessage(content='{"ticker": "AAPL", "transaction_type": "BUY", "quantity": 10.0, "price": 150.00, "transaction_date": "2024-01-15", "currency": "USD"}')  # Parse
        ]

        mock_transaction_service.add_transaction.return_value = {
            'id': 123,
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'quantity': 10.0,
            'price': 150.00
        }

        initial_state = create_initial_state()
        initial_state["messages"] = [
            HumanMessage(content="I bought 10 shares of AAPL at $150 on 2024-01-15")
        ]

        result = graph.invoke(initial_state)

        assert result["user_intent"] == "log_transaction"
        # Transaction should be logged
        assert mock_transaction_service.add_transaction.called or result["pending_transaction"] is not None

    def test_log_transaction_multi_turn(self, graph, mock_llm, mock_transaction_service):
        """Test: Multi-turn conversation to collect transaction details."""
        mock_llm.invoke.side_effect = [
            AIMessage(content="log_transaction"),  # Intent
            AIMessage(content='{"ticker": "AAPL", "transaction_type": "BUY"}'),  # Partial info
            AIMessage(content="How many shares did you buy?"),  # Ask for quantity
        ]

        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="I bought AAPL")]

        result = graph.invoke(initial_state)

        assert result["user_intent"] == "log_transaction"
        # Should have pending transaction waiting for more info
        assert result["pending_transaction"] is not None or result["next_action"] == "continue"


@pytest.mark.integration
class TestGenerateReportWorkflow:
    """Test generate_report workflow (partial - without full implementation)."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.agent.nodes._portfolio_service') as mock:
            yield mock

    @pytest.fixture
    def mock_market_service(self):
        """Mock MarketService."""
        with patch('src.agent.nodes._market_service') as mock:
            yield mock

    @pytest.fixture
    def graph(self):
        """Create agent graph."""
        return create_agent_graph(checkpointer=None)

    def test_generate_report_intent_routing(self, graph, mock_llm, mock_portfolio_service, mock_market_service):
        """Test: Generate report intent is classified and routed correctly."""
        mock_llm.invoke.return_value = AIMessage(content="generate_report")

        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_positions': 2,
            'total_value': 10000.00,
            'positions': [
                {'ticker': 'AAPL', 'quantity': 10.0},
                {'ticker': 'MSFT', 'quantity': 5.0}
            ]
        }

        mock_market_service.get_current_price.return_value = {'price': 175.50, 'currency': 'USD'}

        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="Generate a portfolio report")]

        result = graph.invoke(initial_state)

        assert result["user_intent"] == "generate_report"
        assert result["portfolio_summary"] is not None


@pytest.mark.integration
class TestGeneralChatWorkflow:
    """Test general_chat workflow."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    @pytest.fixture
    def graph(self):
        """Create agent graph."""
        return create_agent_graph(checkpointer=None)

    def test_general_chat_greeting(self, graph, mock_llm):
        """Test: General greeting conversation."""
        mock_llm.invoke.side_effect = [
            AIMessage(content="general_chat"),
            AIMessage(content="Hello! I'm your investment portfolio assistant. How can I help you today?")
        ]

        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="Hello!")]

        result = graph.invoke(initial_state)

        assert result["user_intent"] == "general_chat"
        assert result["next_action"] == "end"

    def test_general_chat_help_request(self, graph, mock_llm):
        """Test: User asks for help."""
        mock_llm.invoke.side_effect = [
            AIMessage(content="general_chat"),
            AIMessage(content="I can help you track your portfolio, log transactions, and generate performance reports. What would you like to do?")
        ]

        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="What can you do?")]

        result = graph.invoke(initial_state)

        assert result["user_intent"] == "general_chat"


@pytest.mark.integration
class TestMemoryPersistence:
    """Test conversation memory persistence across invocations."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.agent.nodes._portfolio_service') as mock:
            yield mock

    def test_memory_persists_across_invocations(self, mock_llm, mock_portfolio_service):
        """Test: Memory persists conversation context across multiple invocations."""
        # Create graph with memory
        checkpointer = MemorySaver()
        graph = create_agent_graph(checkpointer=checkpointer)

        config = {"configurable": {"thread_id": "test_thread_001"}}

        # First invocation
        mock_llm.invoke.side_effect = [
            AIMessage(content="query_portfolio"),
            AIMessage(content="Your portfolio is worth $15,000.")
        ]

        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_value': 15000.00,
            'total_positions': 3
        }

        state1 = create_initial_state()
        state1["messages"] = [HumanMessage(content="What's my portfolio value?")]

        result1 = graph.invoke(state1, config=config)

        # Second invocation (should have context from first)
        mock_llm.invoke.side_effect = [
            AIMessage(content="general_chat"),
            AIMessage(content="Your portfolio increased by $500 since last time.")
        ]

        state2 = create_initial_state()
        state2["messages"] = [HumanMessage(content="How has it changed?")]

        result2 = graph.invoke(state2, config=config)

        # Verify messages accumulated
        assert len(result2["messages"]) >= 4  # 2 from first, 2 from second

    def test_different_threads_isolated(self, mock_llm, mock_portfolio_service):
        """Test: Different thread IDs maintain separate conversations."""
        checkpointer = MemorySaver()
        graph = create_agent_graph(checkpointer=checkpointer)

        mock_llm.invoke.return_value = AIMessage(content="general_chat")

        # Thread 1
        config1 = {"configurable": {"thread_id": "user_1"}}
        state1 = create_initial_state()
        state1["messages"] = [HumanMessage(content="Hello from user 1")]

        result1 = graph.invoke(state1, config=config1)

        # Thread 2
        config2 = {"configurable": {"thread_id": "user_2"}}
        state2 = create_initial_state()
        state2["messages"] = [HumanMessage(content="Hello from user 2")]

        result2 = graph.invoke(state2, config=config2)

        # Each thread should only have its own messages
        assert "user 1" not in str(result2["messages"])
        assert "user 2" not in str(result1["messages"])


@pytest.mark.integration
class TestErrorHandlingWorkflows:
    """Test error handling in workflows."""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM."""
        with patch('src.agent.nodes._llm') as mock:
            yield mock

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.agent.nodes._portfolio_service') as mock:
            yield mock

    @pytest.fixture
    def graph(self):
        """Create agent graph."""
        return create_agent_graph(checkpointer=None)

    def test_service_error_handling(self, graph, mock_llm, mock_portfolio_service):
        """Test: Service error is caught and added to errors list."""
        mock_llm.invoke.return_value = AIMessage(content="query_portfolio")

        mock_portfolio_service.get_portfolio_summary.side_effect = Exception("Database connection failed")

        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="What's my portfolio value?")]

        result = graph.invoke(initial_state)

        # Should have error recorded
        assert len(result["errors"]) > 0
        assert "Database connection failed" in str(result["errors"])

    def test_llm_error_handling(self, graph, mock_llm):
        """Test: LLM error handling."""
        mock_llm.invoke.side_effect = Exception("API rate limit exceeded")

        initial_state = create_initial_state()
        initial_state["messages"] = [HumanMessage(content="Hello")]

        result = graph.invoke(initial_state)

        # Should handle gracefully
        assert len(result["errors"]) > 0 or result["next_action"] == "end"
