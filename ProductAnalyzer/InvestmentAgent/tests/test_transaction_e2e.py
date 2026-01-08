"""
End-to-end integration tests for transaction logging through the full agent graph.
Tests the complete flow from intent classification to database save.
"""

import pytest
from datetime import date
from unittest.mock import Mock, patch, MagicMock
from langchain_core.messages import HumanMessage

from src.agent.graph import create_agent_with_memory
from src.agent.state import create_initial_state


class TestTransactionE2E:
    """End-to-end tests for transaction logging workflow"""

    @patch('src.agent.nodes._transaction_service')
    @patch('src.agent.nodes._llm')
    def test_complete_transaction_flow_single_message(self, mock_llm, mock_txn_service):
        """
        Test complete flow: user message → intent classification → extraction → confirmation → save

        Flow:
        1. User: "I bought 10 AAPL at $150 on Jan 5"
        2. Agent classifies intent as "log_transaction"
        3. Agent extracts complete data
        4. Agent shows confirmation
        5. User: "yes"
        6. Agent saves to database
        """
        from src.agent.schemas import TransactionExtraction, TransactionConfirmation

        # Create agent with memory
        agent = create_agent_with_memory()

        # Configure thread for conversation
        thread_id = "test_e2e_single"
        config = {"configurable": {"thread_id": thread_id}}

        # Setup mocks
        mock_structured_llm = Mock()
        mock_llm.with_structured_output.return_value = mock_structured_llm

        # Mock intent classification
        mock_llm.invoke.return_value = Mock(content="log_transaction")

        # Mock transaction extraction
        extraction = TransactionExtraction(
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.0,
            transaction_date=date(2026, 1, 5),
            currency="USD",
            confidence=1.0
        )
        extraction.update_completeness()

        mock_structured_llm.invoke.return_value = extraction

        # First invocation - extract transaction
        result1 = agent.invoke(
            {"messages": [HumanMessage(content="I bought 10 AAPL at $150 on Jan 5")]},
            config=config
        )

        # Verify confirmation requested
        assert len(result1["messages"]) > 0
        last_message = result1["messages"][-1].content
        assert "Is this correct?" in last_message
        assert "AAPL" in last_message

        # Verify pending transaction stored
        state = agent.get_state(config)
        assert state.values.get("pending_transaction") is not None
        assert state.values["pending_transaction"]["ticker"] == "AAPL"

        # Mock confirmation
        confirmation = TransactionConfirmation(confirmed=True, modifications=None)
        mock_structured_llm.invoke.return_value = confirmation

        # Setup transaction service mock
        mock_txn_service.add_transaction.return_value = 123

        # Second invocation - confirm
        result2 = agent.invoke(
            {"messages": [HumanMessage(content="yes")]},
            config=config
        )

        # Verify transaction saved
        mock_txn_service.add_transaction.assert_called_once()
        call_args = mock_txn_service.add_transaction.call_args[1]
        assert call_args["ticker"] == "AAPL"
        assert call_args["quantity"] == 10.0

        # Verify success message
        last_message = result2["messages"][-1].content
        assert "saved successfully" in last_message.lower()

        # Verify pending transaction cleared
        final_state = agent.get_state(config)
        assert final_state.values.get("pending_transaction") is None

    @patch('src.agent.nodes._llm')
    def test_complete_transaction_flow_multi_turn(self, mock_llm):
        """
        Test multi-turn flow where agent asks for missing information

        Flow:
        1. User: "I bought AAPL"
        2. Agent: "How many shares?"
        3. User: "10"
        4. Agent: "What was the price?"
        5. User: "$150"
        6. Agent: "When was this?"
        7. User: "yesterday"
        8. Agent shows confirmation
        """
        from src.agent.schemas import TransactionExtraction

        # Create agent with memory
        agent = create_agent_with_memory()

        thread_id = "test_e2e_multi"
        config = {"configurable": {"thread_id": thread_id}}

        # Setup mocks
        mock_structured_llm = Mock()
        mock_llm.with_structured_output.return_value = mock_structured_llm

        # Mock intent classification (always log_transaction)
        mock_llm.invoke.return_value = Mock(content="log_transaction")

        # Turn 1: ticker only
        extraction1 = TransactionExtraction(
            ticker="AAPL",
            confidence=0.5
        )
        mock_structured_llm.invoke.return_value = extraction1

        result1 = agent.invoke(
            {"messages": [HumanMessage(content="I bought AAPL")]},
            config=config
        )

        # Should ask for more info
        last_message = result1["messages"][-1].content
        assert "AAPL" in last_message
        # Should NOT have confirmation yet
        assert "Is this correct?" not in last_message

        # Verify partial data stored
        state1 = agent.get_state(config)
        assert state1.values["pending_transaction"]["ticker"] == "AAPL"
        assert state1.values["pending_transaction"]["is_complete"] is False

        # Turn 2: add quantity
        extraction2 = TransactionExtraction(
            quantity=10.0,
            confidence=0.6
        )
        mock_structured_llm.invoke.return_value = extraction2

        result2 = agent.invoke(
            {"messages": [HumanMessage(content="10 shares")]},
            config=config
        )

        # Should have merged data
        state2 = agent.get_state(config)
        assert state2.values["pending_transaction"]["ticker"] == "AAPL"
        assert state2.values["pending_transaction"]["quantity"] == 10.0
        assert state2.values["pending_transaction"]["is_complete"] is False

    @patch('src.agent.nodes._llm')
    def test_transaction_cancellation_flow(self, mock_llm):
        """Test that user can cancel/modify transaction during confirmation"""
        from src.agent.schemas import TransactionExtraction, TransactionConfirmation

        agent = create_agent_with_memory()
        thread_id = "test_e2e_cancel"
        config = {"configurable": {"thread_id": thread_id}}

        # Setup mocks
        mock_structured_llm = Mock()
        mock_llm.with_structured_output.return_value = mock_structured_llm
        mock_llm.invoke.return_value = Mock(content="log_transaction")

        # Complete extraction
        extraction = TransactionExtraction(
            ticker="MSFT",
            transaction_type="SELL",
            quantity=5.0,
            price=420.0,
            transaction_date=date(2026, 1, 4),
            currency="USD",
            confidence=1.0
        )
        extraction.update_completeness()
        mock_structured_llm.invoke.return_value = extraction

        # First message - extract
        result1 = agent.invoke(
            {"messages": [HumanMessage(content="I sold 5 MSFT at $420 yesterday")]},
            config=config
        )

        assert "Is this correct?" in result1["messages"][-1].content

        # User declines
        confirmation = TransactionConfirmation(
            confirmed=False,
            modifications="Change quantity to 10"
        )
        mock_structured_llm.invoke.return_value = confirmation

        result2 = agent.invoke(
            {"messages": [HumanMessage(content="no, it was 10 shares")]},
            config=config
        )

        # Should ask what to change
        assert "what would you like to change" in result2["messages"][-1].content.lower()

        # Verify transaction still pending
        state = agent.get_state(config)
        assert state.values.get("transaction_confirmed") is False

    @patch('src.agent.nodes._llm')
    def test_intent_classification_routes_to_transaction(self, mock_llm):
        """Test that transaction-related messages are correctly routed"""
        from src.agent.schemas import TransactionExtraction

        agent = create_agent_with_memory()
        thread_id = "test_e2e_routing"
        config = {"configurable": {"thread_id": thread_id}}

        # Setup mocks
        mock_structured_llm = Mock()
        mock_llm.with_structured_output.return_value = mock_structured_llm

        # Mock intent classification to return log_transaction
        mock_llm.invoke.return_value = Mock(content="log_transaction")

        # Mock extraction
        extraction = TransactionExtraction(
            ticker="GOOGL",
            transaction_type="BUY",
            quantity=3.0,
            confidence=0.7
        )
        mock_structured_llm.invoke.return_value = extraction

        # Send transaction message
        result = agent.invoke(
            {"messages": [HumanMessage(content="I bought 3 shares of GOOGL")]},
            config=config
        )

        # Verify intent was classified
        state = agent.get_state(config)
        assert state.values.get("user_intent") == "log_transaction"

        # Verify transaction node was executed (pending_transaction exists)
        assert state.values.get("pending_transaction") is not None
        assert state.values["pending_transaction"]["ticker"] == "GOOGL"


class TestTransactionGraphRouting:
    """Test graph routing logic for transaction flow"""

    def test_graph_has_transaction_node(self):
        """Verify transaction logger node is in the graph"""
        agent = create_agent_with_memory()

        # Get graph nodes
        nodes = agent.get_graph().nodes

        # Verify transaction node exists
        assert "log_transaction" in nodes

    def test_intent_classification_routes_correctly(self):
        """Verify intent classifier has route to log_transaction"""
        from src.agent.edges import route_by_intent
        from src.agent.state import create_initial_state

        # Create state with log_transaction intent
        state = create_initial_state()
        state["user_intent"] = "log_transaction"

        # Route should go to log_transaction
        route = route_by_intent(state)
        assert route == "log_transaction"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
