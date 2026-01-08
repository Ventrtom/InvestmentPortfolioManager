"""
Unit tests for transaction LangChain tools.
Tests tool functions with mocked services.
"""

import pytest
from unittest.mock import patch, Mock

from src.tools.transaction_tools import (
    add_transaction_tool,
    list_transactions_tool,
    get_transaction_by_id_tool,
    update_transaction_tool,
    delete_transaction_tool,
    get_transaction_summary_tool
)
from src.utils.exceptions import ValidationError, TransactionError


@pytest.mark.unit
class TestAddTransactionTool:
    """Test add_transaction_tool with mocked service."""

    @pytest.fixture
    def mock_transaction_service(self):
        """Mock TransactionService."""
        with patch('src.tools.transaction_tools._transaction_service') as mock:
            yield mock

    def test_add_transaction_success(self, mock_transaction_service):
        """Test successful transaction addition."""
        mock_transaction_service.add_transaction.return_value = {
            'id': 123,
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'quantity': 10.0,
            'price': 150.00
        }

        result = add_transaction_tool.invoke({
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'quantity': 10.0,
            'price': 150.00,
            'transaction_date': '2024-01-15',
            'currency': 'USD'
        })

        assert 'Transaction added successfully' in result
        assert 'ID: 123' in result
        assert 'BUY 10.0 shares of AAPL' in result
        assert 'USD 150.00' in result

        mock_transaction_service.add_transaction.assert_called_once()

    def test_add_transaction_with_fees(self, mock_transaction_service):
        """Test adding transaction with fees."""
        mock_transaction_service.add_transaction.return_value = {
            'id': 124,
            'ticker': 'MSFT',
            'transaction_type': 'SELL',
            'quantity': 5.0,
            'price': 420.00
        }

        result = add_transaction_tool.invoke({
            'ticker': 'MSFT',
            'transaction_type': 'SELL',
            'quantity': 5.0,
            'price': 420.00,
            'transaction_date': '2024-02-01',
            'currency': 'USD',
            'fees': 9.99,
            'notes': 'Partial exit'
        })

        assert 'Transaction added successfully' in result
        assert 'SELL' in result
        assert 'MSFT' in result

    def test_add_transaction_validation_error(self, mock_transaction_service):
        """Test validation error handling."""
        mock_transaction_service.add_transaction.side_effect = ValidationError("Invalid quantity")

        result = add_transaction_tool.invoke({
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'quantity': -10.0,  # Invalid
            'price': 150.00,
            'transaction_date': '2024-01-15'
        })

        assert 'Validation error' in result
        assert 'Invalid quantity' in result

    def test_add_transaction_error(self, mock_transaction_service):
        """Test transaction error handling."""
        mock_transaction_service.add_transaction.side_effect = TransactionError("Database error")

        result = add_transaction_tool.invoke({
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'quantity': 10.0,
            'price': 150.00,
            'transaction_date': '2024-01-15'
        })

        assert 'Transaction error' in result
        assert 'Database error' in result


@pytest.mark.unit
class TestListTransactionsTool:
    """Test list_transactions_tool with mocked service."""

    @pytest.fixture
    def mock_transaction_service(self):
        """Mock TransactionService."""
        with patch('src.tools.transaction_tools._transaction_service') as mock:
            yield mock

    def test_list_transactions_all(self, mock_transaction_service):
        """Test listing all transactions."""
        mock_transaction_service.get_transactions.return_value = [
            {
                'id': 1,
                'ticker': 'AAPL',
                'transaction_type': 'BUY',
                'quantity': 10.0,
                'price': 150.00,
                'transaction_date': '2024-01-15',
                'currency': 'USD',
                'fees': 0.0,
                'notes': None
            },
            {
                'id': 2,
                'ticker': 'MSFT',
                'transaction_type': 'BUY',
                'quantity': 5.0,
                'price': 380.00,
                'transaction_date': '2024-01-20',
                'currency': 'USD',
                'fees': 5.00,
                'notes': 'Initial purchase'
            }
        ]

        result = list_transactions_tool.invoke({})

        assert 'Found 2 transaction(s)' in result
        assert 'AAPL' in result
        assert 'MSFT' in result
        assert 'BUY' in result
        assert 'fees: USD 5.00' in result
        assert 'Initial purchase' in result

    def test_list_transactions_by_ticker(self, mock_transaction_service):
        """Test listing transactions filtered by ticker."""
        mock_transaction_service.get_transactions.return_value = [
            {
                'id': 1,
                'ticker': 'AAPL',
                'transaction_type': 'BUY',
                'quantity': 10.0,
                'price': 150.00,
                'transaction_date': '2024-01-15',
                'currency': 'USD',
                'fees': 0.0,
                'notes': None
            }
        ]

        result = list_transactions_tool.invoke({'ticker': 'AAPL'})

        assert 'Found 1 transaction(s)' in result
        assert 'AAPL' in result

        # Verify service was called with uppercase ticker
        mock_transaction_service.get_transactions.assert_called_once()
        call_args = mock_transaction_service.get_transactions.call_args
        assert call_args[1]['ticker'] == 'AAPL'

    def test_list_transactions_empty(self, mock_transaction_service):
        """Test listing when no transactions found."""
        mock_transaction_service.get_transactions.return_value = []

        result = list_transactions_tool.invoke({})

        assert 'No transactions found matching the criteria' in result

    def test_list_transactions_error(self, mock_transaction_service):
        """Test error handling."""
        mock_transaction_service.get_transactions.side_effect = Exception("Database error")

        result = list_transactions_tool.invoke({})

        assert 'Error listing transactions' in result
        assert 'Database error' in result


@pytest.mark.unit
class TestGetTransactionByIdTool:
    """Test get_transaction_by_id_tool with mocked service."""

    @pytest.fixture
    def mock_transaction_service(self):
        """Mock TransactionService."""
        with patch('src.tools.transaction_tools._transaction_service') as mock:
            yield mock

    def test_get_transaction_success(self, mock_transaction_service):
        """Test successful transaction retrieval."""
        mock_transaction_service.get_transaction_by_id.return_value = {
            'id': 123,
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'quantity': 10.0,
            'price': 150.00,
            'transaction_date': '2024-01-15',
            'currency': 'USD',
            'exchange': 'NASDAQ',
            'fees': 5.00,
            'notes': 'Initial purchase',
            'source': 'MANUAL',
            'created_at': '2024-01-15 10:30:00'
        }

        result = get_transaction_by_id_tool.invoke({'transaction_id': 123})

        assert 'Transaction ID: 123' in result
        assert 'Ticker: AAPL' in result
        assert 'Type: BUY' in result
        assert 'Quantity: 10.0' in result
        assert 'Exchange: NASDAQ' in result
        assert 'Fees: USD 5.00' in result
        assert 'Notes: Initial purchase' in result

    def test_get_transaction_not_found(self, mock_transaction_service):
        """Test getting non-existent transaction."""
        mock_transaction_service.get_transaction_by_id.return_value = None

        result = get_transaction_by_id_tool.invoke({'transaction_id': 999})

        assert 'Transaction with ID 999 not found' in result

    def test_get_transaction_error(self, mock_transaction_service):
        """Test error handling."""
        mock_transaction_service.get_transaction_by_id.side_effect = Exception("Database error")

        result = get_transaction_by_id_tool.invoke({'transaction_id': 123})

        assert 'Error getting transaction' in result


@pytest.mark.unit
class TestUpdateTransactionTool:
    """Test update_transaction_tool with mocked service."""

    @pytest.fixture
    def mock_transaction_service(self):
        """Mock TransactionService."""
        with patch('src.tools.transaction_tools._transaction_service') as mock:
            yield mock

    def test_update_transaction_success(self, mock_transaction_service):
        """Test successful transaction update."""
        mock_transaction_service.update_transaction.return_value = {
            'id': 123,
            'ticker': 'AAPL'
        }

        result = update_transaction_tool.invoke({
            'transaction_id': 123,
            'price': 155.50,
            'notes': 'Corrected price'
        })

        assert 'Transaction 123 updated successfully' in result

        mock_transaction_service.update_transaction.assert_called_once_with(
            123,
            price=155.50,
            notes='Corrected price'
        )

    def test_update_transaction_no_fields(self, mock_transaction_service):
        """Test update with no fields specified."""
        result = update_transaction_tool.invoke({'transaction_id': 123})

        assert 'No fields specified for update' in result
        mock_transaction_service.update_transaction.assert_not_called()

    def test_update_transaction_error(self, mock_transaction_service):
        """Test error handling."""
        mock_transaction_service.update_transaction.side_effect = TransactionError("Update failed")

        result = update_transaction_tool.invoke({
            'transaction_id': 123,
            'price': 155.50
        })

        assert 'Transaction error' in result
        assert 'Update failed' in result


@pytest.mark.unit
class TestDeleteTransactionTool:
    """Test delete_transaction_tool with mocked service."""

    @pytest.fixture
    def mock_transaction_service(self):
        """Mock TransactionService."""
        with patch('src.tools.transaction_tools._transaction_service') as mock:
            yield mock

    def test_delete_transaction_success(self, mock_transaction_service):
        """Test successful transaction deletion."""
        mock_transaction_service.delete_transaction.return_value = True

        result = delete_transaction_tool.invoke({'transaction_id': 123})

        assert 'Transaction 123 deleted successfully' in result
        assert 'Positions recalculated' in result

    def test_delete_transaction_failed(self, mock_transaction_service):
        """Test failed deletion."""
        mock_transaction_service.delete_transaction.return_value = False

        result = delete_transaction_tool.invoke({'transaction_id': 123})

        assert 'Failed to delete transaction 123' in result

    def test_delete_transaction_error(self, mock_transaction_service):
        """Test error handling."""
        mock_transaction_service.delete_transaction.side_effect = TransactionError("Delete failed")

        result = delete_transaction_tool.invoke({'transaction_id': 123})

        assert 'Transaction error' in result
        assert 'Delete failed' in result


@pytest.mark.unit
class TestGetTransactionSummaryTool:
    """Test get_transaction_summary_tool with mocked service."""

    @pytest.fixture
    def mock_transaction_service(self):
        """Mock TransactionService."""
        with patch('src.tools.transaction_tools._transaction_service') as mock:
            yield mock

    def test_get_summary_success(self, mock_transaction_service):
        """Test successful transaction summary retrieval."""
        mock_transaction_service.get_transaction_summary.return_value = {
            'total_transactions': 25,
            'total_buys': 15,
            'total_sells': 8,
            'total_dividends': 2,
            'total_invested': 50000.00,
            'total_divested': 20000.00,
            'net_invested': 30000.00
        }

        result = get_transaction_summary_tool.invoke({})

        assert 'Transaction Summary' in result
        assert 'Total Transactions: 25' in result
        assert 'Buy Transactions: 15' in result
        assert 'Sell Transactions: 8' in result
        assert 'Dividend Transactions: 2' in result
        assert '$50000.00' in result
        assert '$20000.00' in result
        assert '$30000.00' in result

    def test_get_summary_error(self, mock_transaction_service):
        """Test error handling."""
        mock_transaction_service.get_transaction_summary.side_effect = Exception("Summary error")

        result = get_transaction_summary_tool.invoke({})

        assert 'Error getting transaction summary' in result
        assert 'Summary error' in result
