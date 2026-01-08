"""
Unit tests for TransactionService.
Tests all business logic with mocked database and repositories.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session

from src.services.transaction_service import TransactionService
from src.data.models import Transaction, Position
from src.utils.exceptions import (
    ValidationError,
    TransactionError,
    InvalidTransactionError
)


@pytest.mark.unit
class TestTransactionService:
    """Test TransactionService business logic."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database."""
        db = Mock()
        db.session_scope = MagicMock()
        return db

    @pytest.fixture
    def service(self, mock_db):
        """Create TransactionService with mocked database."""
        return TransactionService(db=mock_db)

    def test_add_transaction_buy_success(self, service, mock_db):
        """Test adding a BUY transaction successfully."""
        # Setup mock session
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Mock transaction creation
        mock_txn = Mock(spec=Transaction)
        mock_txn.id = 1
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "BUY"
        mock_txn.quantity = 10.0
        mock_txn.price = 150.00
        mock_txn.currency = "USD"
        mock_txn.transaction_date = datetime(2024, 1, 15)
        mock_txn.exchange = "NASDAQ"
        mock_txn.fees = 5.00
        mock_txn.notes = None
        mock_txn.source = "manual"
        mock_txn.created_at = datetime.now()

        with patch('src.services.transaction_service.TransactionRepository') as MockRepo:
            MockRepo.create.return_value = mock_txn
            MockRepo.get_all.return_value = []  # No duplicates

            with patch.object(service, '_update_position') as mock_update:
                result = service.add_transaction(
                    ticker="AAPL",
                    transaction_type="BUY",
                    quantity=10.0,
                    price=150.00,
                    transaction_date="2024-01-15",
                    currency="USD",
                    exchange="NASDAQ",
                    fees=5.00
                )

                assert result['id'] == 1
                assert result['ticker'] == "AAPL"
                assert result['transaction_type'] == "BUY"
                assert result['quantity'] == 10.0
                assert result['price'] == 150.00

                # Verify update_position was called
                mock_update.assert_called_once()

    def test_add_transaction_invalid_ticker(self, service):
        """Test adding transaction with invalid ticker raises ValidationError."""
        with pytest.raises(ValidationError, match="Ticker cannot be empty"):
            service.add_transaction(
                ticker="",
                transaction_type="BUY",
                quantity=10.0,
                price=150.00,
                transaction_date="2024-01-15"
            )

    def test_add_transaction_invalid_type(self, service):
        """Test adding transaction with invalid type raises ValidationError."""
        with pytest.raises(ValidationError, match="Invalid transaction type"):
            service.add_transaction(
                ticker="AAPL",
                transaction_type="INVALID",
                quantity=10.0,
                price=150.00,
                transaction_date="2024-01-15"
            )

    def test_add_transaction_negative_quantity(self, service):
        """Test adding transaction with negative quantity raises ValidationError."""
        with pytest.raises(ValidationError, match="Quantity must be positive"):
            service.add_transaction(
                ticker="AAPL",
                transaction_type="BUY",
                quantity=-10.0,
                price=150.00,
                transaction_date="2024-01-15"
            )

    def test_add_transaction_zero_price(self, service):
        """Test adding transaction with zero price raises ValidationError."""
        with pytest.raises(ValidationError, match="Price must be positive"):
            service.add_transaction(
                ticker="AAPL",
                transaction_type="BUY",
                quantity=10.0,
                price=0.0,
                transaction_date="2024-01-15"
            )

    def test_add_transaction_negative_fees(self, service):
        """Test adding transaction with negative fees raises ValidationError."""
        with pytest.raises(ValidationError, match="Fees cannot be negative"):
            service.add_transaction(
                ticker="AAPL",
                transaction_type="BUY",
                quantity=10.0,
                price=150.00,
                transaction_date="2024-01-15",
                fees=-5.0
            )

    def test_add_transaction_invalid_date(self, service):
        """Test adding transaction with invalid date raises ValidationError."""
        with pytest.raises(ValidationError):
            service.add_transaction(
                ticker="AAPL",
                transaction_type="BUY",
                quantity=10.0,
                price=150.00,
                transaction_date="invalid-date"
            )

    def test_add_transaction_sell_success(self, service, mock_db):
        """Test adding a SELL transaction successfully."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_txn = Mock(spec=Transaction)
        mock_txn.id = 2
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "SELL"
        mock_txn.quantity = 5.0
        mock_txn.price = 160.00
        mock_txn.currency = "USD"
        mock_txn.transaction_date = datetime(2024, 2, 15)
        mock_txn.exchange = "NASDAQ"
        mock_txn.fees = 3.00
        mock_txn.notes = None
        mock_txn.source = "manual"
        mock_txn.created_at = datetime.now()

        with patch('src.services.transaction_service.TransactionRepository') as MockRepo:
            MockRepo.create.return_value = mock_txn
            MockRepo.get_all.return_value = []

            with patch.object(service, '_update_position') as mock_update:
                result = service.add_transaction(
                    ticker="AAPL",
                    transaction_type="SELL",
                    quantity=5.0,
                    price=160.00,
                    transaction_date="2024-02-15",
                    fees=3.00
                )

                assert result['transaction_type'] == "SELL"
                mock_update.assert_called_once()

    def test_add_transaction_dividend(self, service, mock_db):
        """Test adding a DIVIDEND transaction (no position update)."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_txn = Mock(spec=Transaction)
        mock_txn.id = 3
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "DIVIDEND"
        mock_txn.quantity = 1.0  # Dividends still need quantity > 0 for validation
        mock_txn.price = 0.95
        mock_txn.currency = "USD"
        mock_txn.transaction_date = datetime(2024, 3, 15)
        mock_txn.exchange = "NASDAQ"
        mock_txn.fees = 0.00
        mock_txn.notes = "Dividend payment"
        mock_txn.source = "manual"
        mock_txn.created_at = datetime.now()

        with patch('src.services.transaction_service.TransactionRepository') as MockRepo:
            MockRepo.create.return_value = mock_txn
            MockRepo.get_all.return_value = []

            with patch.object(service, '_update_position') as mock_update:
                result = service.add_transaction(
                    ticker="AAPL",
                    transaction_type="DIVIDEND",
                    quantity=1.0,  # Positive quantity
                    price=0.95,
                    transaction_date="2024-03-15",
                    notes="Dividend payment"
                )

                assert result['transaction_type'] == "DIVIDEND"
                # Update position should NOT be called for dividends
                mock_update.assert_not_called()

    def test_update_position_buy_new(self, service):
        """Test _update_position creates new position on first BUY."""
        mock_session = Mock(spec=Session)

        mock_txn = Mock(spec=Transaction)
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "BUY"
        mock_txn.quantity = 10.0
        mock_txn.price = 150.00
        mock_txn.fees = 5.00
        mock_txn.currency = "USD"
        mock_txn.exchange = "NASDAQ"

        with patch('src.services.transaction_service.PositionRepository') as MockPosRepo:
            MockPosRepo.get_by_ticker.return_value = None  # No existing position

            service._update_position(mock_session, mock_txn)

            # Should create new position
            MockPosRepo.create.assert_called_once()
            call_args = MockPosRepo.create.call_args[1]

            assert call_args['ticker'] == "AAPL"
            assert call_args['quantity'] == 10.0
            assert call_args['total_cost'] == 1505.00  # 10 * 150 + 5
            assert call_args['avg_cost_basis'] == 150.50  # 1505 / 10

    def test_update_position_buy_existing(self, service):
        """Test _update_position updates existing position on BUY."""
        mock_session = Mock(spec=Session)

        # Existing position
        mock_position = Mock(spec=Position)
        mock_position.id = 1
        mock_position.ticker = "AAPL"
        mock_position.quantity = 10.0
        mock_position.total_cost = 1500.00
        mock_position.avg_cost_basis = 150.00

        # New transaction
        mock_txn = Mock(spec=Transaction)
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "BUY"
        mock_txn.quantity = 5.0
        mock_txn.price = 160.00
        mock_txn.fees = 3.00
        mock_txn.currency = "USD"
        mock_txn.exchange = "NASDAQ"

        with patch('src.services.transaction_service.PositionRepository') as MockPosRepo:
            MockPosRepo.get_by_ticker.return_value = mock_position

            service._update_position(mock_session, mock_txn)

            # Should update position
            MockPosRepo.update.assert_called_once()
            call_args = MockPosRepo.update.call_args[1]

            # New quantity: 10 + 5 = 15
            assert call_args['quantity'] == 15.0
            # New total cost: 1500 + (5 * 160) + 3 = 2303
            assert call_args['total_cost'] == 2303.00
            # New avg cost: 2303 / 15 = 153.53
            assert abs(call_args['avg_cost_basis'] - 153.533333) < 0.01

    def test_update_position_sell_success(self, service):
        """Test _update_position reduces position on SELL."""
        mock_session = Mock(spec=Session)

        # Existing position
        mock_position = Mock(spec=Position)
        mock_position.id = 1
        mock_position.ticker = "AAPL"
        mock_position.quantity = 10.0
        mock_position.total_cost = 1500.00
        mock_position.avg_cost_basis = 150.00

        # Sell transaction
        mock_txn = Mock(spec=Transaction)
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "SELL"
        mock_txn.quantity = 3.0
        mock_txn.price = 170.00

        with patch('src.services.transaction_service.PositionRepository') as MockPosRepo:
            MockPosRepo.get_by_ticker.return_value = mock_position

            service._update_position(mock_session, mock_txn)

            # Should update with reduced quantity
            MockPosRepo.update.assert_called_once()
            call_args = MockPosRepo.update.call_args[1]

            # New quantity: 10 - 3 = 7
            assert call_args['quantity'] == 7.0

    def test_update_position_sell_no_position(self, service):
        """Test _update_position raises error when selling without position."""
        mock_session = Mock(spec=Session)

        mock_txn = Mock(spec=Transaction)
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "SELL"
        mock_txn.quantity = 10.0
        mock_txn.price = 150.00

        with patch('src.services.transaction_service.PositionRepository') as MockPosRepo:
            MockPosRepo.get_by_ticker.return_value = None  # No position

            with pytest.raises(InvalidTransactionError, match="no position exists"):
                service._update_position(mock_session, mock_txn)

    def test_update_position_sell_insufficient_quantity(self, service):
        """Test _update_position raises error when selling more than available."""
        mock_session = Mock(spec=Session)

        # Existing position with only 5 shares
        mock_position = Mock(spec=Position)
        mock_position.ticker = "AAPL"
        mock_position.quantity = 5.0

        # Trying to sell 10 shares
        mock_txn = Mock(spec=Transaction)
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "SELL"
        mock_txn.quantity = 10.0
        mock_txn.price = 150.00

        with patch('src.services.transaction_service.PositionRepository') as MockPosRepo:
            MockPosRepo.get_by_ticker.return_value = mock_position

            with pytest.raises(InvalidTransactionError, match="only 5.0 available"):
                service._update_position(mock_session, mock_txn)

    def test_update_position_sell_close_position(self, service):
        """Test _update_position closes position when selling all shares."""
        mock_session = Mock(spec=Session)

        # Existing position with 10 shares
        mock_position = Mock(spec=Position)
        mock_position.id = 1
        mock_position.ticker = "AAPL"
        mock_position.quantity = 10.0
        mock_position.total_cost = 1500.00

        # Selling all 10 shares
        mock_txn = Mock(spec=Transaction)
        mock_txn.ticker = "AAPL"
        mock_txn.transaction_type = "SELL"
        mock_txn.quantity = 10.0
        mock_txn.price = 170.00

        with patch('src.services.transaction_service.PositionRepository') as MockPosRepo:
            MockPosRepo.get_by_ticker.return_value = mock_position

            service._update_position(mock_session, mock_txn)

            # Should delete position (new quantity = 0)
            MockPosRepo.delete.assert_called_once_with(mock_session, 1)
            MockPosRepo.update.assert_not_called()

    def test_check_duplicate_no_duplicates(self, service, mock_db):
        """Test _check_duplicate with no existing transactions."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.transaction_service.TransactionRepository') as MockRepo:
            MockRepo.get_all.return_value = []

            # Should not raise error
            service._check_duplicate(
                "AAPL",
                "BUY",
                10.0,
                datetime(2024, 1, 15)
            )

    def test_check_duplicate_warns_on_similar_transaction(self, service, mock_db):
        """Test _check_duplicate warns but doesn't error on similar transaction."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Existing similar transaction
        mock_existing = Mock(spec=Transaction)
        mock_existing.id = 1
        mock_existing.ticker = "AAPL"
        mock_existing.quantity = 10.0  # Same quantity
        mock_existing.transaction_date = datetime(2024, 1, 15, 10, 0)

        with patch('src.services.transaction_service.TransactionRepository') as MockRepo:
            MockRepo.get_all.return_value = [mock_existing]

            # Should warn but not raise error
            service._check_duplicate(
                "AAPL",
                "BUY",
                10.0,
                datetime(2024, 1, 15, 10, 2)  # Within 5 min window
            )
