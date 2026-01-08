"""
Integration tests for service chain interactions.

Tests how services work together:
- Transaction → Position Update → Portfolio Valuation
- Portfolio → Market Data → Currency Conversion
- Analytics Pipeline: Performance → Diversification → Risk
- Error propagation across services
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, Mock

from src.services.transaction_service import TransactionService
from src.services.portfolio_service import PortfolioService
from src.services.market_service import MarketService
from src.services.currency_service import CurrencyService
from src.utils.exceptions import ValidationError, TransactionError


@pytest.mark.integration
class TestTransactionToPortfolioChain:
    """Test transaction → position → portfolio valuation chain."""

    @pytest.fixture
    def transaction_service(self, db_session):
        """Create TransactionService instance."""
        return TransactionService()

    @pytest.fixture
    def portfolio_service(self, db_session):
        """Create PortfolioService instance."""
        return PortfolioService()

    @pytest.fixture
    def mock_market_service(self):
        """Mock MarketService for consistent prices."""
        with patch('src.services.portfolio_service.MarketService') as mock:
            instance = mock.return_value
            instance.get_current_price.side_effect = lambda ticker, exchange=None: {
                'AAPL': {'price': 175.50, 'currency': 'USD'},
                'MSFT': {'price': 420.00, 'currency': 'USD'},
                'VTI': {'price': 220.00, 'currency': 'USD'},
                'GOOGL': {'price': 140.00, 'currency': 'USD'}
            }.get(ticker, {'price': 100.00, 'currency': 'USD'})
            yield instance

    def test_single_transaction_to_portfolio(self, transaction_service, portfolio_service, mock_market_service):
        """Test: Single BUY transaction → Position created → Portfolio summary."""
        # Add transaction
        txn = transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD',
            exchange='NASDAQ',
            fees=5.00
        )

        assert txn['id'] is not None
        assert txn['ticker'] == 'AAPL'

        # Portfolio should reflect the transaction
        summary = portfolio_service.get_portfolio_summary()

        assert summary['total_positions'] == 1
        assert summary['total_cost'] == 1505.00  # 10 * 150 + 5 fees
        assert summary['total_value'] == 1755.00  # 10 * 175.50 (mocked price)
        assert summary['total_unrealized_gain'] == 250.00

    def test_multiple_transactions_aggregation(self, transaction_service, portfolio_service, mock_market_service):
        """Test: Multiple transactions → Correct position aggregation."""
        # Buy 10 AAPL at 150
        transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )

        # Buy another 5 AAPL at 160
        transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=5.0,
            price=160.00,
            transaction_date=datetime(2024, 2, 15),
            currency='USD'
        )

        # Sell 3 AAPL at 170
        transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='SELL',
            quantity=3.0,
            price=170.00,
            transaction_date=datetime(2024, 3, 15),
            currency='USD'
        )

        summary = portfolio_service.get_portfolio_summary()

        assert summary['total_positions'] == 1

        # Should have 12 shares remaining (10 + 5 - 3)
        positions = summary['positions']
        assert len(positions) == 1
        assert positions[0]['ticker'] == 'AAPL'
        assert positions[0]['quantity'] == 12.0

    def test_multi_ticker_portfolio(self, transaction_service, portfolio_service, mock_market_service):
        """Test: Multiple tickers → Portfolio with multiple positions."""
        # Buy AAPL
        transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )

        # Buy MSFT
        transaction_service.add_transaction(
            ticker='MSFT',
            transaction_type='BUY',
            quantity=5.0,
            price=400.00,
            transaction_date=datetime(2024, 1, 20),
            currency='USD'
        )

        # Buy VTI
        transaction_service.add_transaction(
            ticker='VTI',
            transaction_type='BUY',
            quantity=15.0,
            price=200.00,
            transaction_date=datetime(2024, 2, 1),
            currency='USD'
        )

        summary = portfolio_service.get_portfolio_summary()

        assert summary['total_positions'] == 3
        tickers = [p['ticker'] for p in summary['positions']]
        assert 'AAPL' in tickers
        assert 'MSFT' in tickers
        assert 'VTI' in tickers


@pytest.mark.integration
class TestPortfolioToMarketDataChain:
    """Test portfolio → market data → valuation chain."""

    @pytest.fixture
    def portfolio_service(self, db_session):
        """Create PortfolioService instance."""
        return PortfolioService()

    @pytest.fixture
    def transaction_service(self, db_session):
        """Create TransactionService for setup."""
        return TransactionService()

    @pytest.fixture
    def setup_portfolio(self, transaction_service):
        """Setup test portfolio with multiple positions."""
        transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )
        transaction_service.add_transaction(
            ticker='MSFT',
            transaction_type='BUY',
            quantity=5.0,
            price=400.00,
            transaction_date=datetime(2024, 1, 20),
            currency='USD'
        )

    def test_market_data_fetching_for_positions(self, portfolio_service, setup_portfolio):
        """Test: Portfolio positions → Fetch market data for each."""
        with patch('src.services.portfolio_service.MarketService') as mock_market:
            instance = mock_market.return_value
            instance.get_current_price.return_value = {'price': 175.50, 'currency': 'USD'}

            summary = portfolio_service.get_portfolio_summary()

            # Should have called market service for each position
            assert instance.get_current_price.call_count >= 1

    def test_market_data_failure_handling(self, portfolio_service, setup_portfolio):
        """Test: Market data API failure → Graceful handling."""
        with patch('src.services.portfolio_service.MarketService') as mock_market:
            instance = mock_market.return_value
            instance.get_current_price.side_effect = Exception("API timeout")

            # Should not crash, but may have None prices
            summary = portfolio_service.get_portfolio_summary()
            assert summary is not None


@pytest.mark.integration
class TestMultiServiceIntegration:
    """Test integration between multiple services."""

    @pytest.fixture
    def transaction_service(self, db_session):
        """Create TransactionService for setup."""
        return TransactionService()

    @pytest.fixture
    def portfolio_service(self, db_session):
        """Create PortfolioService."""
        return PortfolioService()

    @pytest.fixture
    def currency_service(self, db_session):
        """Create CurrencyService."""
        return CurrencyService()

    @pytest.fixture
    def setup_multi_currency_portfolio(self, transaction_service):
        """Setup portfolio with multiple currencies."""
        # USD transaction
        transaction_service.add_transaction(
            ticker='AAPL',
            transaction_type='BUY',
            quantity=10.0,
            price=150.00,
            transaction_date=datetime(2024, 1, 15),
            currency='USD'
        )

        # EUR transaction
        transaction_service.add_transaction(
            ticker='SAP',
            transaction_type='BUY',
            quantity=5.0,
            price=120.00,
            transaction_date=datetime(2024, 1, 20),
            currency='EUR'
        )

    def test_multi_currency_portfolio_valuation(self, portfolio_service, currency_service, setup_multi_currency_portfolio):
        """Test: Portfolio with multiple currencies is valued correctly."""
        with patch('src.services.portfolio_service.MarketService') as mock_market:
            instance = mock_market.return_value
            instance.get_current_price.side_effect = lambda ticker, exchange=None: {
                'AAPL': {'price': 175.50, 'currency': 'USD'},
                'SAP': {'price': 130.00, 'currency': 'EUR'}
            }.get(ticker, {'price': 100.00, 'currency': 'USD'})

            with patch.object(currency_service, 'normalize_to_base', side_effect=lambda amount, currency: amount if currency == 'USD' else amount * 1.1):
                summary = portfolio_service.get_portfolio_summary()

                assert summary is not None
                assert summary['total_positions'] == 2

    def test_service_transaction_consistency(self, transaction_service, portfolio_service):
        """Test: Transactions and portfolio remain consistent."""
        with patch('src.services.portfolio_service.MarketService') as mock_market:
            instance = mock_market.return_value
            instance.get_current_price.return_value = {'price': 150.00, 'currency': 'USD'}

            # Add transaction
            transaction_service.add_transaction(
                ticker='TEST',
                transaction_type='BUY',
                quantity=10.0,
                price=100.00,
                transaction_date=datetime(2024, 1, 15),
                currency='USD'
            )

            # Portfolio should reflect it
            summary = portfolio_service.get_portfolio_summary()

            assert summary['total_positions'] >= 1

            # Get transaction summary
            txn_summary = transaction_service.get_transaction_summary()

            assert txn_summary['total_transactions'] >= 1


@pytest.mark.integration
class TestErrorPropagation:
    """Test how errors propagate through service chains."""

    @pytest.fixture
    def transaction_service(self, db_session):
        """Create TransactionService instance."""
        return TransactionService()

    def test_validation_error_stops_chain(self, transaction_service):
        """Test: Validation error in transaction prevents position update."""
        with pytest.raises(ValidationError):
            transaction_service.add_transaction(
                ticker='INVALID@TICKER',
                transaction_type='BUY',
                quantity=10.0,
                price=150.00,
                transaction_date=datetime(2024, 1, 15),
                currency='USD'
            )

    def test_database_error_propagation(self, transaction_service):
        """Test: Database error propagates correctly."""
        with patch('src.data.repositories.TransactionRepository.create') as mock_create:
            mock_create.side_effect = Exception("Database connection failed")

            with pytest.raises(TransactionError):
                transaction_service.add_transaction(
                    ticker='AAPL',
                    transaction_type='BUY',
                    quantity=10.0,
                    price=150.00,
                    transaction_date=datetime(2024, 1, 15),
                    currency='USD'
                )
