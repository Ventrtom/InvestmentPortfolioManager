"""
Integration tests for database persistence.

Tests database integrity:
- Transaction commit/rollback
- Concurrent session handling
- Data integrity after service calls
- Foreign key constraints
- Cascade operations
"""

import pytest
from datetime import datetime
from sqlalchemy.exc import IntegrityError

from src.data.database import Database
from src.data.models import Transaction, Position
from src.data.repositories import TransactionRepository, PositionRepository
from src.services.transaction_service import TransactionService
from src.services.portfolio_service import PortfolioService


@pytest.mark.integration
class TestTransactionPersistence:
    """Test transaction data persistence."""

    @pytest.fixture
    def transaction_repo(self, db_session):
        """Create TransactionRepository."""
        return TransactionRepository()

    @pytest.fixture
    def transaction_service(self, db_session):
        """Create TransactionService."""
        return TransactionService()

    def test_transaction_commit_persistence(self, transaction_repo, db_session):
        """Test: Transaction persists after commit."""
        # Create transaction
        txn_data = {
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'quantity': 10.0,
            'price': 150.00,
            'transaction_date': datetime(2024, 1, 15),
            'currency': 'USD',
            'exchange': 'NASDAQ',
            'fees': 5.00,
            'source': 'MANUAL'
        }

        txn = transaction_repo.create(txn_data)
        txn_id = txn.id

        # Commit
        db_session.commit()

        # Retrieve in new session
        db_session.expunge_all()  # Clear session cache

        retrieved = transaction_repo.get_by_id(txn_id)

        assert retrieved is not None
        assert retrieved.ticker == 'AAPL'
        assert retrieved.quantity == 10.0
        assert retrieved.price == 150.00

    def test_transaction_rollback(self, transaction_repo, db_session):
        """Test: Transaction rollback removes uncommitted data."""
        txn_data = {
            'ticker': 'MSFT',
            'transaction_type': 'BUY',
            'quantity': 5.0,
            'price': 400.00,
            'transaction_date': datetime(2024, 1, 20),
            'currency': 'USD'
        }

        txn = transaction_repo.create(txn_data)
        txn_id = txn.id

        # Rollback instead of commit
        db_session.rollback()

        # Should not exist
        retrieved = transaction_repo.get_by_id(txn_id)
        assert retrieved is None

    def test_service_layer_commit(self, transaction_service, db_session):
        """Test: Service layer commits transactions correctly."""
        txn = transaction_service.add_transaction(
            ticker='GOOGL',
            transaction_type='BUY',
            quantity=3.0,
            price=140.00,
            transaction_date=datetime(2024, 2, 1),
            currency='USD'
        )

        txn_id = txn['id']

        # Should persist
        db_session.expunge_all()

        repo = TransactionRepository()
        retrieved = repo.get_by_id(txn_id)

        assert retrieved is not None
        assert retrieved.ticker == 'GOOGL'


@pytest.mark.integration
class TestPositionRecalculation:
    """Test position recalculation persistence."""

    @pytest.fixture
    def transaction_service(self, db_session):
        """Create TransactionService."""
        return TransactionService()

    @pytest.fixture
    def position_repo(self, db_session):
        """Create PositionRepository."""
        return PositionRepository()

    def test_position_created_after_transaction(self, transaction_service, position_repo, db_session):
        """Test: Position is created after first transaction."""
        # Add transaction
        transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )

        db_session.commit()

        # Position should exist
        positions = position_repo.get_all_active()

        assert len(positions) >= 1
        aapl_position = next((p for p in positions if p.ticker == 'AAPL'), None)
        assert aapl_position is not None
        assert aapl_position.quantity == 10.0

    def test_position_updated_after_additional_transaction(self, transaction_service, position_repo, db_session):
        """Test: Position updates after second transaction."""
        # First transaction
        transaction_service.add_transaction(
            ticker='MSFT',
            transaction_type='BUY',
            quantity=5.0,
            price=400.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )

        db_session.commit()

        # Second transaction
        transaction_service.add_transaction(
            ticker='MSFT',
            transaction_type='BUY',
            quantity=3.0,
            price=420.00,
            transaction_date=datetime(2024, 2, 15),
            currency='USD'
        )

        db_session.commit()

        # Position should have aggregated quantity
        positions = position_repo.get_all_active()
        msft_position = next((p for p in positions if p.ticker == 'MSFT'), None)

        assert msft_position is not None
        assert msft_position.quantity == 8.0  # 5 + 3

    def test_position_closed_after_full_sell(self, transaction_service, position_repo, db_session):
        """Test: Position is_active=False after selling all shares."""
        # Buy
        transaction_service.add_transaction(
            ticker='VTI',
            transaction_type='BUY',
            quantity=10.0,
            price=200.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )

        db_session.commit()

        # Sell all
        transaction_service.add_transaction(
            ticker='VTI',
            transaction_type='SELL',
            quantity=10.0,
            price=220.00,
            transaction_date=datetime(2024, 3, 15),
            currency='USD'
        )

        db_session.commit()

        # Position should exist but not be active
        all_positions = position_repo.get_all()
        vti_position = next((p for p in all_positions if p.ticker == 'VTI'), None)

        assert vti_position is not None
        assert vti_position.quantity == 0.0
        assert vti_position.is_active is False


@pytest.mark.integration
class TestDataIntegrity:
    """Test data integrity constraints."""

    @pytest.fixture
    def transaction_repo(self, db_session):
        """Create TransactionRepository."""
        return TransactionRepository()

    def test_required_fields_constraint(self, transaction_repo, db_session):
        """Test: Required fields must be present."""
        # Missing ticker
        with pytest.raises(Exception):  # Could be IntegrityError or ValidationError
            transaction_repo.create({
                'transaction_type': 'BUY',
                'quantity': 10.0,
                'price': 150.00,
                'transaction_date': datetime(2024, 1, 15),
                'currency': 'USD'
            })
            db_session.commit()

    def test_duplicate_transactions_allowed(self, transaction_repo, db_session):
        """Test: Duplicate transactions are allowed (legitimate use case)."""
        txn_data = {
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'quantity': 10.0,
            'price': 150.00,
            'transaction_date': datetime(2024, 1, 15),
            'currency': 'USD'
        }

        # Create first
        txn1 = transaction_repo.create(txn_data)
        db_session.commit()

        # Create duplicate
        txn2 = transaction_repo.create(txn_data)
        db_session.commit()

        # Both should exist with different IDs
        assert txn1.id != txn2.id


@pytest.mark.integration
class TestConcurrentSessions:
    """Test concurrent database session handling."""

    def test_multiple_services_same_database(self, db_session):
        """Test: Multiple services can operate on same database."""
        transaction_service = TransactionService()
        portfolio_service = PortfolioService()

        # Add transaction via transaction service
        transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )

        # Read via portfolio service
        with patch('src.services.portfolio_service.MarketService') as mock:
            instance = mock.return_value
            instance.get_current_price.return_value = {'price': 175.50, 'currency': 'USD'}

            summary = portfolio_service.get_portfolio_summary()

            assert summary is not None
            assert summary['total_positions'] >= 1


@pytest.mark.integration
class TestTransactionDeletion:
    """Test transaction deletion and cascade effects."""

    @pytest.fixture
    def transaction_service(self, db_session):
        """Create TransactionService."""
        return TransactionService()

    @pytest.fixture
    def transaction_repo(self, db_session):
        """Create TransactionRepository."""
        return TransactionRepository()

    @pytest.fixture
    def position_repo(self, db_session):
        """Create PositionRepository."""
        return PositionRepository()

    def test_delete_transaction_recalculates_position(self, transaction_service, transaction_repo, position_repo, db_session):
        """Test: Deleting transaction recalculates positions."""
        # Add two transactions
        txn1 = transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )

        txn2 = transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=5.0,
            price=160.00,
            transaction_date=datetime(2024, 2, 15),
            currency='USD'
        )

        db_session.commit()

        # Delete first transaction
        success = transaction_service.delete_transaction(txn1['id'])
        assert success is True

        db_session.commit()

        # Position should reflect only second transaction
        positions = position_repo.get_all_active()
        aapl_position = next((p for p in positions if p.ticker == 'AAPL'), None)

        assert aapl_position is not None
        assert aapl_position.quantity == 5.0  # Only second transaction
