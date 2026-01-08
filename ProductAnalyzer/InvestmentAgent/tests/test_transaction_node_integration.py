"""
Integration tests for transaction_logger_node with full extraction flow.
Tests multi-turn conversation, confirmation, and database saving.
"""

import pytest
from datetime import date, datetime
from unittest.mock import Mock, patch, MagicMock
from langchain_core.messages import HumanMessage, AIMessage

from src.agent.nodes import transaction_logger_node
from src.agent.state import create_initial_state
from src.agent.schemas import TransactionExtraction, TransactionConfirmation


class TestTransactionLoggerNodeIntegration:
    """Integration tests for transaction logger node"""

    @patch('src.agent.nodes._llm')
    def test_single_message_complete_extraction(self, mock_llm):
        """Test complete transaction in single message"""
        # Setup mock LLM to return complete extraction
        mock_structured_llm = Mock()
        mock_structured_llm.invoke.return_value = TransactionExtraction(
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.50,
            transaction_date=date(2026, 1, 5),
            currency="USD",
            confidence=1.0
        )
        mock_llm.with_structured_output.return_value = mock_structured_llm

        # Create initial state with user message
        state = create_initial_state()
        state["messages"] = [
            HumanMessage(content="I bought 10 shares of AAPL at $150.50 on January 5th, 2026")
        ]
        state["user_intent"] = "log_transaction"

        # Call node
        result = transaction_logger_node(state)

        # Verify response asks for confirmation
        assert len(result["messages"]) == 1
        ai_message = result["messages"][0]
        assert "Is this correct?" in ai_message.content
        assert "AAPL" in ai_message.content

        # Verify pending transaction stored
        assert result["pending_transaction"] is not None
        assert result["pending_transaction"]["ticker"] == "AAPL"
        assert result["pending_transaction"]["is_complete"] is True

    @patch('src.agent.nodes._llm')
    def test_partial_extraction_asks_for_missing_fields(self, mock_llm):
        """Test partial extraction asks for missing fields"""
        # Setup mock LLM to return partial extraction (missing price and date)
        mock_structured_llm = Mock()
        mock_structured_llm.invoke.return_value = TransactionExtraction(
            ticker="MSFT",
            transaction_type="BUY",
            quantity=5.0,
            confidence=0.8
        )
        mock_llm.with_structured_output.return_value = mock_structured_llm

        # Create state
        state = create_initial_state()
        state["messages"] = [
            HumanMessage(content="I bought 5 shares of MSFT")
        ]

        # Call node
        result = transaction_logger_node(state)

        # Verify asks for missing field
        ai_message = result["messages"][0]
        assert "price" in ai_message.content.lower() or "when" in ai_message.content.lower()

        # Verify partial data stored
        assert result["pending_transaction"] is not None
        assert result["pending_transaction"]["ticker"] == "MSFT"
        assert result["pending_transaction"]["quantity"] == 5.0
        assert result["pending_transaction"]["is_complete"] is False

    @patch('src.agent.nodes._llm')
    def test_multi_turn_merge(self, mock_llm):
        """Test merging data across multiple turns"""
        # First turn: partial data
        first_extraction = TransactionExtraction(
            ticker="GOOGL",
            quantity=3.0,
            confidence=0.7
        )

        # Second turn: add price
        second_extraction = TransactionExtraction(
            price=2800.0,
            confidence=0.8
        )

        # Setup mock for first call
        mock_structured_llm_1 = Mock()
        mock_structured_llm_1.invoke.return_value = first_extraction
        mock_llm.with_structured_output.return_value = mock_structured_llm_1

        # First call - partial extraction
        state = create_initial_state()
        state["messages"] = [HumanMessage(content="I bought 3 shares of GOOGL")]

        result1 = transaction_logger_node(state)

        # Should have pending transaction
        assert result1["pending_transaction"]["ticker"] == "GOOGL"
        assert result1["pending_transaction"]["quantity"] == 3.0

        # Second call - add price
        # Setup new mock for second call
        mock_structured_llm_2 = Mock()
        mock_structured_llm_2.invoke.return_value = second_extraction
        mock_llm.with_structured_output.return_value = mock_structured_llm_2

        state2 = create_initial_state()
        state2["messages"] = [HumanMessage(content="The price was $2800")]
        state2["pending_transaction"] = result1["pending_transaction"]

        result2 = transaction_logger_node(state2)

        # Should have merged data
        pending = result2["pending_transaction"]
        assert pending is not None, "Pending transaction should not be None"
        assert pending["ticker"] == "GOOGL"
        assert pending["quantity"] == 3.0
        assert pending["price"] == 2800.0

    @patch('src.agent.nodes._transaction_service')
    @patch('src.agent.nodes._llm')
    def test_confirmation_saves_to_database(self, mock_llm, mock_txn_service):
        """Test confirming saves transaction to database"""
        # Setup mock confirmation
        mock_confirmation_llm = Mock()
        mock_confirmation_llm.invoke.return_value = TransactionConfirmation(
            confirmed=True,
            modifications=None
        )
        mock_llm.with_structured_output.return_value = mock_confirmation_llm

        # Setup mock transaction service
        mock_txn_service.add_transaction.return_value = 123  # Mock transaction ID

        # Create state with complete pending transaction
        state = create_initial_state()
        state["messages"] = [HumanMessage(content="yes")]
        state["pending_transaction"] = {
            "ticker": "TSLA",
            "transaction_type": "BUY",
            "quantity": 20.0,
            "price": 250.0,
            "transaction_date": date(2026, 1, 5),
            "currency": "USD",
            "exchange": None,
            "notes": None,
            "is_complete": True,
            "missing_fields": [],
            "confidence": 1.0
        }

        # Call node
        result = transaction_logger_node(state)

        # Verify transaction saved
        mock_txn_service.add_transaction.assert_called_once()
        call_args = mock_txn_service.add_transaction.call_args[1]
        assert call_args["ticker"] == "TSLA"
        assert call_args["quantity"] == 20.0
        assert call_args["price"] == 250.0

        # Verify success message
        ai_message = result["messages"][0]
        assert "saved successfully" in ai_message.content.lower()
        assert "TSLA" in ai_message.content

        # Verify pending transaction cleared
        assert result["pending_transaction"] is None

    @patch('src.agent.nodes._llm')
    def test_confirmation_decline_keeps_pending(self, mock_llm):
        """Test declining confirmation keeps transaction pending"""
        # Setup mock confirmation (declined)
        mock_confirmation_llm = Mock()
        mock_confirmation_llm.invoke.return_value = TransactionConfirmation(
            confirmed=False,
            modifications="Change price to $155"
        )
        mock_llm.with_structured_output.return_value = mock_confirmation_llm

        # Create state with pending transaction
        state = create_initial_state()
        state["messages"] = [HumanMessage(content="no, the price should be $155")]
        state["pending_transaction"] = {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 10.0,
            "price": 150.0,
            "transaction_date": date(2026, 1, 5),
            "currency": "USD",
            "exchange": None,
            "notes": None,
            "is_complete": True,
            "missing_fields": [],
            "confidence": 1.0
        }

        # Call node
        result = transaction_logger_node(state)

        # Verify asks what to change
        ai_message = result["messages"][0]
        assert "what would you like to change" in ai_message.content.lower()

        # Verify transaction still pending
        assert result["transaction_confirmed"] is False

    @patch('src.agent.nodes._llm')
    def test_error_handling(self, mock_llm):
        """Test error handling when extraction fails"""
        # Setup mock to raise exception
        mock_llm.with_structured_output.side_effect = Exception("LLM API error")

        # Create state
        state = create_initial_state()
        state["messages"] = [HumanMessage(content="I bought some stock")]

        # Call node
        result = transaction_logger_node(state)

        # Verify error message returned
        ai_message = result["messages"][0]
        assert "error" in ai_message.content.lower()

        # Verify error logged in state
        assert len(result["errors"]) > 0

        # Verify pending transaction cleared on error
        assert result["pending_transaction"] is None


class TestTransactionExtractionFlow:
    """Test full conversation flow scenarios"""

    @patch('src.agent.nodes._transaction_service')
    @patch('src.agent.nodes._llm')
    def test_complete_flow_single_message(self, mock_llm, mock_txn_service):
        """Test complete flow: extract -> confirm -> save"""
        # Setup mocks
        mock_structured_llm = Mock()

        # First call: extraction
        mock_structured_llm.invoke.return_value = TransactionExtraction(
            ticker="NVDA",
            transaction_type="BUY",
            quantity=15.0,
            price=500.0,
            transaction_date=date(2026, 1, 5),
            currency="USD",
            confidence=1.0
        )

        mock_llm.with_structured_output.return_value = mock_structured_llm
        mock_txn_service.add_transaction.return_value = 456

        # Step 1: Initial extraction
        state1 = create_initial_state()
        state1["messages"] = [HumanMessage(content="I bought 15 NVDA at $500 on Jan 5")]

        result1 = transaction_logger_node(state1)

        # Should ask for confirmation
        assert "Is this correct?" in result1["messages"][0].content
        assert result1["pending_transaction"]["ticker"] == "NVDA"

        # Step 2: Confirmation
        # Update mock for confirmation
        mock_structured_llm.invoke.return_value = TransactionConfirmation(
            confirmed=True,
            modifications=None
        )

        state2 = create_initial_state()
        state2["messages"] = [HumanMessage(content="yes")]
        state2["pending_transaction"] = result1["pending_transaction"]

        result2 = transaction_logger_node(state2)

        # Should save and clear
        assert "saved successfully" in result2["messages"][0].content.lower()
        assert result2["pending_transaction"] is None
        mock_txn_service.add_transaction.assert_called_once()

    @patch('src.agent.nodes._llm')
    def test_complete_flow_multi_turn(self, mock_llm):
        """Test flow with multiple turns to collect data"""
        mock_structured_llm = Mock()

        # Turn 1: ticker only
        mock_structured_llm.invoke.return_value = TransactionExtraction(
            ticker="AMZN",
            confidence=0.5
        )
        mock_llm.with_structured_output.return_value = mock_structured_llm

        state1 = create_initial_state()
        state1["messages"] = [HumanMessage(content="I bought Amazon stock")]

        result1 = transaction_logger_node(state1)

        # Should ask for more info
        assert result1["pending_transaction"]["ticker"] == "AMZN"
        assert not result1["pending_transaction"]["is_complete"]

        # Turn 2: add quantity
        mock_structured_llm.invoke.return_value = TransactionExtraction(
            quantity=8.0,
            confidence=0.7
        )

        state2 = create_initial_state()
        state2["messages"] = [HumanMessage(content="8 shares")]
        state2["pending_transaction"] = result1["pending_transaction"]

        result2 = transaction_logger_node(state2)

        # Should have ticker + quantity
        assert result2["pending_transaction"]["ticker"] == "AMZN"
        assert result2["pending_transaction"]["quantity"] == 8.0
        assert not result2["pending_transaction"]["is_complete"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
