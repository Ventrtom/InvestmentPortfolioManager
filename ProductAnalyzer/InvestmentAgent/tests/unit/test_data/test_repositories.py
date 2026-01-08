"""
Unit tests for repository layer (CRUD operations).

Tests all repository classes with edge cases and error conditions.
Uses in-memory SQLite database for isolation.
"""

import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.data.models import Base, Transaction, Position, MarketDataCache, CurrencyRate
from src.data.repositories import (
    TransactionRepository,
    PositionRepository,
    MarketDataRepository,
    CurrencyRateRepository
)


# ============================================================================
# TransactionRepository Tests
# ============================================================================

@pytest.mark.unit
class TestTransactionRepository:
    """Test TransactionRepository CRUD operations."""

    def test_create_transaction(self, db_session):
        """Test creating a new transaction."""
        txn = TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency="USD",
            exchange="NASDAQ",
            fees=5.00
        )

        assert txn.id is not None
        assert txn.ticker == "AAPL"
        assert txn.transaction_type == "BUY"
        assert txn.quantity == 10.0
        assert txn.price == 150.00
        assert txn.fees == 5.00

    def test_get_transaction_by_id(self, db_session):
        """Test retrieving transaction by ID."""
        # Create transaction
        txn = TransactionRepository.create(
            db_session,
            ticker="MSFT",
            transaction_type="BUY",
            quantity=5.0,
            price=380.00,
            transaction_date=datetime(2024, 1, 20),
            currency="USD"
        )
        db_session.commit()

        # Retrieve it
        retrieved = TransactionRepository.get_by_id(db_session, txn.id)

        assert retrieved is not None
        assert retrieved.id == txn.id
        assert retrieved.ticker == "MSFT"
        assert retrieved.quantity == 5.0

    def test_get_transaction_by_nonexistent_id(self, db_session):
        """Test retrieving transaction with non-existent ID."""
        retrieved = TransactionRepository.get_by_id(db_session, 99999)
        assert retrieved is None

    def test_get_all_transactions(self, db_session, sample_transactions):
        """Test retrieving all transactions."""
        # Create multiple transactions
        for txn_data in sample_transactions:
            TransactionRepository.create(db_session, **txn_data)
        db_session.commit()

        # Retrieve all
        transactions = TransactionRepository.get_all(db_session)

        assert len(transactions) == len(sample_transactions)
        assert all(isinstance(txn, Transaction) for txn in transactions)

    def test_get_transactions_with_ticker_filter(self, db_session):
        """Test filtering transactions by ticker."""
        # Create transactions for multiple tickers
        TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency="USD"
        )
        TransactionRepository.create(
            db_session,
            ticker="MSFT",
            transaction_type="BUY",
            quantity=5.0,
            price=380.00,
            transaction_date=datetime(2024, 1, 20),
            currency="USD"
        )
        TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="SELL",
            quantity=5.0,
            price=160.00,
            transaction_date=datetime(2024, 2, 10),
            currency="USD"
        )
        db_session.commit()

        # Filter by AAPL
        aapl_transactions = TransactionRepository.get_all(db_session, ticker="AAPL")

        assert len(aapl_transactions) == 2
        assert all(txn.ticker == "AAPL" for txn in aapl_transactions)

    def test_get_transactions_with_type_filter(self, db_session):
        """Test filtering transactions by type."""
        TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency="USD"
        )
        TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="SELL",
            quantity=5.0,
            price=160.00,
            transaction_date=datetime(2024, 2, 10),
            currency="USD"
        )
        db_session.commit()

        # Filter by BUY
        buy_transactions = TransactionRepository.get_all(
            db_session,
            transaction_type="BUY"
        )

        assert len(buy_transactions) == 1
        assert buy_transactions[0].transaction_type == "BUY"

    def test_get_transactions_with_date_range_filter(self, db_session):
        """Test filtering transactions by date range."""
        TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency="USD"
        )
        TransactionRepository.create(
            db_session,
            ticker="MSFT",
            transaction_type="BUY",
            quantity=5.0,
            price=380.00,
            transaction_date=datetime(2024, 2, 20),
            currency="USD"
        )
        TransactionRepository.create(
            db_session,
            ticker="VTI",
            transaction_type="BUY",
            quantity=15.0,
            price=200.00,
            transaction_date=datetime(2024, 3, 15),
            currency="USD"
        )
        db_session.commit()

        # Filter February transactions
        feb_transactions = TransactionRepository.get_all(
            db_session,
            start_date=datetime(2024, 2, 1),
            end_date=datetime(2024, 2, 28)
        )

        assert len(feb_transactions) == 1
        assert feb_transactions[0].ticker == "MSFT"

    def test_update_transaction(self, db_session):
        """Test updating an existing transaction."""
        txn = TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency="USD"
        )
        db_session.commit()

        # Update quantity and price
        updated = TransactionRepository.update(
            db_session,
            txn.id,
            quantity=15.0,
            price=155.00
        )

        assert updated is not None
        assert updated.quantity == 15.0
        assert updated.price == 155.00
        assert updated.ticker == "AAPL"  # Unchanged field

    def test_update_nonexistent_transaction(self, db_session):
        """Test updating non-existent transaction returns None."""
        updated = TransactionRepository.update(
            db_session,
            99999,
            quantity=20.0
        )
        assert updated is None

    def test_delete_transaction(self, db_session):
        """Test deleting a transaction."""
        txn = TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency="USD"
        )
        db_session.commit()
        txn_id = txn.id

        # Delete it
        result = TransactionRepository.delete(db_session, txn_id)
        db_session.commit()

        assert result is True

        # Verify it's gone
        deleted_txn = TransactionRepository.get_by_id(db_session, txn_id)
        assert deleted_txn is None

    def test_delete_nonexistent_transaction(self, db_session):
        """Test deleting non-existent transaction returns False."""
        result = TransactionRepository.delete(db_session, 99999)
        assert result is False

    def test_get_tickers(self, db_session):
        """Test retrieving unique tickers."""
        # Create transactions for multiple tickers
        for ticker in ["AAPL", "MSFT", "AAPL", "VTI", "MSFT"]:
            TransactionRepository.create(
                db_session,
                ticker=ticker,
                transaction_type="BUY",
                quantity=10.0,
                price=100.00,
                transaction_date=datetime(2024, 1, 15),
                currency="USD"
            )
        db_session.commit()

        tickers = TransactionRepository.get_tickers(db_session)

        assert len(tickers) == 3
        assert set(tickers) == {"AAPL", "MSFT", "VTI"}

    def test_transaction_ordering_by_date(self, db_session):
        """Test transactions are ordered by date (newest first)."""
        # Create transactions in random order
        TransactionRepository.create(
            db_session,
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 2, 15),
            currency="USD"
        )
        TransactionRepository.create(
            db_session,
            ticker="MSFT",
            transaction_type="BUY",
            quantity=5.0,
            price=380.00,
            transaction_date=datetime(2024, 1, 15),
            currency="USD"
        )
        TransactionRepository.create(
            db_session,
            ticker="VTI",
            transaction_type="BUY",
            quantity=15.0,
            price=200.00,
            transaction_date=datetime(2024, 3, 15),
            currency="USD"
        )
        db_session.commit()

        transactions = TransactionRepository.get_all(db_session)

        # Should be ordered by date descending (newest first)
        assert transactions[0].transaction_date.month == 3
        assert transactions[1].transaction_date.month == 2
        assert transactions[2].transaction_date.month == 1


# ============================================================================
# PositionRepository Tests
# ============================================================================

@pytest.mark.unit
class TestPositionRepository:
    """Test PositionRepository CRUD operations."""

    def test_create_position(self, db_session):
        """Test creating a new position."""
        position = PositionRepository.create(
            db_session,
            ticker="AAPL",
            quantity=10.0,
            avg_cost_basis=150.00,
            total_cost=1500.00
        )

        assert position.id is not None
        assert position.ticker == "AAPL"
        assert position.quantity == 10.0
        assert position.avg_cost_basis == 150.00

    def test_get_position_by_ticker(self, db_session):
        """Test retrieving position by ticker."""
        PositionRepository.create(
            db_session,
            ticker="MSFT",
            quantity=5.0,
            avg_cost_basis=380.00,
            total_cost=1900.00
        )
        db_session.commit()

        position = PositionRepository.get_by_ticker(db_session, "MSFT")

        assert position is not None
        assert position.ticker == "MSFT"
        assert position.quantity == 5.0

    def test_get_all_positions(self, db_session):
        """Test retrieving all positions with quantity > 0."""
        # Create positions
        PositionRepository.create(
            db_session,
            ticker="AAPL",
            quantity=10.0,
            avg_cost_basis=150.00,
            total_cost=1500.00
        )
        PositionRepository.create(
            db_session,
            ticker="MSFT",
            quantity=5.0,
            avg_cost_basis=380.00,
            total_cost=1900.00
        )
        # Position with zero quantity (should be excluded)
        PositionRepository.create(
            db_session,
            ticker="VTI",
            quantity=0.0,
            avg_cost_basis=200.00,
            total_cost=0.0
        )
        db_session.commit()

        positions = PositionRepository.get_all(db_session)

        # Should only get positions with quantity > 0
        assert len(positions) == 2
        assert all(pos.quantity > 0 for pos in positions)

    def test_create_or_update_new_position(self, db_session):
        """Test create_or_update creates new position if not exists."""
        position = PositionRepository.create_or_update(
            db_session,
            ticker="AAPL",
            quantity=10.0,
            avg_cost_basis=150.00,
            total_cost=1500.00
        )

        assert position.id is not None
        assert position.ticker == "AAPL"
        assert position.quantity == 10.0

    def test_create_or_update_existing_position(self, db_session):
        """Test create_or_update updates existing position."""
        # Create initial position
        initial = PositionRepository.create(
            db_session,
            ticker="AAPL",
            quantity=10.0,
            avg_cost_basis=150.00,
            total_cost=1500.00
        )
        db_session.commit()
        initial_id = initial.id

        # Update via create_or_update
        updated = PositionRepository.create_or_update(
            db_session,
            ticker="AAPL",
            quantity=15.0,
            avg_cost_basis=155.00,
            total_cost=2325.00
        )

        assert updated.id == initial_id  # Same ID
        assert updated.quantity == 15.0
        assert updated.avg_cost_basis == 155.00

        # Verify only one position exists
        positions = PositionRepository.get_all(db_session)
        assert len([p for p in positions if p.ticker == "AAPL"]) == 1

    def test_update_position_updates_timestamp(self, db_session):
        """Test updating position updates last_updated timestamp."""
        position = PositionRepository.create(
            db_session,
            ticker="AAPL",
            quantity=10.0,
            avg_cost_basis=150.00,
            total_cost=1500.00
        )
        db_session.commit()
        original_timestamp = position.last_updated

        # Wait a moment and update
        import time
        time.sleep(0.1)

        updated = PositionRepository.update(
            db_session,
            position.id,
            quantity=15.0
        )

        assert updated.last_updated > original_timestamp

    def test_delete_position(self, db_session):
        """Test deleting a position."""
        position = PositionRepository.create(
            db_session,
            ticker="AAPL",
            quantity=10.0,
            avg_cost_basis=150.00,
            total_cost=1500.00
        )
        db_session.commit()
        position_id = position.id

        result = PositionRepository.delete(db_session, position_id)
        db_session.commit()

        assert result is True

        # Verify deletion
        deleted = PositionRepository.get_by_ticker(db_session, "AAPL")
        assert deleted is None


# ============================================================================
# MarketDataRepository Tests
# ============================================================================

@pytest.mark.unit
class TestMarketDataRepository:
    """Test MarketDataRepository CRUD operations."""

    def test_create_market_data(self, db_session):
        """Test creating market data cache entry."""
        data = MarketDataRepository.create(
            db_session,
            ticker="AAPL",
            price=175.50,
            currency="USD",
            volume=50000000
        )

        assert data.id is not None
        assert data.ticker == "AAPL"
        assert data.price == 175.50

    def test_create_or_update_creates_new_entry(self, db_session):
        """Test create_or_update creates new entry if not exists."""
        data = MarketDataRepository.create_or_update(
            db_session,
            ticker="AAPL",
            price=175.50,
            currency="USD",
            volume=50000000
        )

        assert data.id is not None
        assert data.ticker == "AAPL"

    def test_create_or_update_replaces_old_entry(self, db_session):
        """Test create_or_update deletes old entry and creates new one."""
        # Create initial entry
        MarketDataRepository.create(
            db_session,
            ticker="AAPL",
            price=170.00,
            currency="USD"
        )
        db_session.commit()

        # Update (should replace)
        updated = MarketDataRepository.create_or_update(
            db_session,
            ticker="AAPL",
            price=175.50,
            currency="USD"
        )
        db_session.commit()

        assert updated.price == 175.50

        # Verify only one entry exists
        all_data = MarketDataRepository.get_all(db_session, ticker="AAPL")
        assert len(all_data) == 1

    def test_get_latest_fresh_data(self, db_session):
        """Test getting latest data that is not expired."""
        # Create fresh data
        MarketDataRepository.create(
            db_session,
            ticker="AAPL",
            price=175.50,
            currency="USD"
        )
        db_session.commit()

        # Get with cutoff time 15 minutes ago
        cutoff = datetime.utcnow() - timedelta(minutes=15)
        latest = MarketDataRepository.get_latest(db_session, "AAPL", cutoff)

        assert latest is not None
        assert latest.ticker == "AAPL"
        assert latest.price == 175.50

    def test_get_latest_expired_data_returns_none(self, db_session):
        """Test getting expired data returns None."""
        # Create old data (backdate it)
        old_data = MarketDataCache(
            ticker="AAPL",
            price=170.00,
            currency="USD",
            timestamp=datetime.utcnow() - timedelta(hours=2)
        )
        db_session.add(old_data)
        db_session.commit()

        # Get with cutoff time 15 minutes ago
        cutoff = datetime.utcnow() - timedelta(minutes=15)
        latest = MarketDataRepository.get_latest(db_session, "AAPL", cutoff)

        # Should return None because data is older than cutoff
        assert latest is None

    def test_get_multiple_tickers(self, db_session):
        """Test getting market data for multiple tickers."""
        # Create data for multiple tickers
        for ticker, price in [("AAPL", 175.50), ("MSFT", 420.00), ("VTI", 220.00)]:
            MarketDataRepository.create(
                db_session,
                ticker=ticker,
                price=price,
                currency="USD"
            )
        db_session.commit()

        # Get multiple
        tickers = ["AAPL", "MSFT"]
        data_list = MarketDataRepository.get_multiple(db_session, tickers, max_age_minutes=15)

        assert len(data_list) >= 2
        ticker_set = {d.ticker for d in data_list}
        assert "AAPL" in ticker_set
        assert "MSFT" in ticker_set


# ============================================================================
# CurrencyRateRepository Tests
# ============================================================================

@pytest.mark.unit
class TestCurrencyRateRepository:
    """Test CurrencyRateRepository CRUD operations."""

    def test_create_currency_rate(self, db_session):
        """Test creating a currency rate."""
        rate = CurrencyRateRepository.create(
            db_session,
            base_currency="USD",
            target_currency="EUR",
            rate=0.92,
            date=datetime(2024, 1, 15)
        )

        assert rate.id is not None
        assert rate.base_currency == "USD"
        assert rate.target_currency == "EUR"
        assert rate.rate == 0.92

    def test_get_latest_rate_fresh(self, db_session):
        """Test getting fresh currency rate."""
        # Create rate
        CurrencyRateRepository.create(
            db_session,
            base_currency="USD",
            target_currency="EUR",
            rate=0.92,
            date=datetime.utcnow()
        )
        db_session.commit()

        # Get latest
        cutoff = datetime.utcnow() - timedelta(days=1)
        rate = CurrencyRateRepository.get_latest(
            db_session,
            "USD",
            "EUR",
            cutoff
        )

        assert rate is not None
        assert rate.rate == 0.92

    def test_create_or_update_creates_new_rate(self, db_session):
        """Test create_or_update creates new rate if not exists."""
        rate = CurrencyRateRepository.create_or_update(
            db_session,
            base_currency="USD",
            target_currency="EUR",
            rate=0.92,
            date=datetime(2024, 1, 15)
        )

        assert rate.id is not None
        assert rate.rate == 0.92

    def test_create_or_update_updates_existing_rate(self, db_session):
        """Test create_or_update updates existing rate for same date."""
        date = datetime(2024, 1, 15)

        # Create initial rate
        initial = CurrencyRateRepository.create(
            db_session,
            base_currency="USD",
            target_currency="EUR",
            rate=0.90,
            date=date
        )
        db_session.commit()
        initial_id = initial.id

        # Update
        updated = CurrencyRateRepository.create_or_update(
            db_session,
            base_currency="USD",
            target_currency="EUR",
            rate=0.92,
            date=date
        )

        assert updated.id == initial_id  # Same ID
        assert updated.rate == 0.92  # Updated rate

    def test_get_latest_rate_same_currency_returns_one(self, db_session):
        """Test getting rate for same currency returns 1.0."""
        rate = CurrencyRateRepository.get_latest_rate(
            db_session,
            "USD",
            "USD"
        )
        assert rate == 1.0

    def test_get_latest_rate_finds_inverse(self, db_session):
        """Test getting rate uses inverse if direct rate not found."""
        # Create EUR->USD rate
        CurrencyRateRepository.create(
            db_session,
            base_currency="EUR",
            target_currency="USD",
            rate=1.09,
            date=datetime.utcnow()
        )
        db_session.commit()

        # Get USD->EUR (should use inverse)
        rate = CurrencyRateRepository.get_latest_rate(
            db_session,
            "USD",
            "EUR"
        )

        assert rate is not None
        assert abs(rate - (1.0 / 1.09)) < 0.01

    def test_get_latest_rate_not_found_returns_none(self, db_session):
        """Test getting non-existent rate returns None."""
        rate = CurrencyRateRepository.get_latest_rate(
            db_session,
            "USD",
            "XYZ"
        )
        assert rate is None
