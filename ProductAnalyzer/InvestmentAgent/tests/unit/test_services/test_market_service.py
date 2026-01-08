"""
Unit tests for MarketService.
Tests market data fetching with caching, fallback logic, and mocked API clients.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session

from src.services.market_service import MarketService
from src.data.models import MarketDataCache
from src.utils.exceptions import MarketDataError


@pytest.mark.unit
class TestMarketService:
    """Test MarketService market data operations."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database."""
        db = Mock()
        db.session_scope = MagicMock()
        return db

    @pytest.fixture
    def mock_yahoo(self):
        """Create mock Yahoo Finance client."""
        mock = Mock()
        mock.get_current_price = Mock(return_value={
            'ticker': 'AAPL',
            'price': 175.50,
            'currency': 'USD',
            'change_percent': 2.5,
            'volume': 50000000,
            'timestamp': datetime.now()
        })
        mock.get_fundamentals = Mock(return_value={
            'sector': 'Technology',
            'industry': 'Consumer Electronics',
            'market_cap': 2700000000000,
            'pe_ratio': 28.5
        })
        return mock

    @pytest.fixture
    def mock_alpha_vantage(self):
        """Create mock Alpha Vantage client."""
        mock = Mock()
        mock.get_quote = Mock(return_value={
            'ticker': 'AAPL',
            'price': 175.50,
            'change_percent': 2.5,
            'volume': 50000000,
            'timestamp': datetime.now()
        })
        mock.get_company_overview = Mock(return_value={
            'sector': 'Technology',
            'industry': 'Consumer Electronics'
        })
        return mock

    @pytest.fixture
    def service(self, mock_db):
        """Create MarketService with mocked database."""
        with patch('src.services.market_service.YahooFinanceClient'):
            with patch('src.services.market_service.AlphaVantageClient'):
                return MarketService(db=mock_db, cache_ttl_minutes=15)

    # ========== get_current_price tests ==========

    def test_get_current_price_from_yahoo(self, service, mock_db, mock_yahoo):
        """Test fetching current price from Yahoo Finance."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = None  # No cache
            MockRepo.create = Mock()

            service.yahoo = mock_yahoo

            result = service.get_current_price('AAPL', use_cache=False)

            assert result is not None
            assert result['price'] == 175.50
            assert result['currency'] == 'USD'
            assert result['source'] == 'yahoo_finance'
            mock_yahoo.get_current_price.assert_called_once_with('AAPL')

    def test_get_current_price_from_cache(self, service, mock_db):
        """Test getting current price from cache."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Mock cached data
        mock_cached = Mock(spec=MarketDataCache)
        mock_cached.ticker = 'AAPL'
        mock_cached.price = 175.50
        mock_cached.currency = 'USD'
        mock_cached.change_percent = 2.5
        mock_cached.volume = 50000000
        mock_cached.market_cap = 2700000000000
        mock_cached.pe_ratio = 28.5
        mock_cached.dividend_yield = 0.5
        mock_cached.sector = 'Technology'
        mock_cached.industry = 'Consumer Electronics'
        mock_cached.beta = 1.2
        mock_cached.fifty_two_week_high = 200.0
        mock_cached.fifty_two_week_low = 120.0
        mock_cached.timestamp = datetime.now()

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = mock_cached

            result = service.get_current_price('AAPL', use_cache=True)

            assert result is not None
            assert result['price'] == 175.50
            assert result['from_cache'] is True
            MockRepo.get_latest.assert_called_once()

    def test_get_current_price_fallback_to_alpha_vantage(self, service, mock_db, mock_yahoo, mock_alpha_vantage):
        """Test fallback to Alpha Vantage when Yahoo fails."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Yahoo fails
        mock_yahoo.get_current_price = Mock(side_effect=Exception("Yahoo API error"))

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = None
            MockRepo.create = Mock()

            service.yahoo = mock_yahoo
            service.alpha_vantage = mock_alpha_vantage

            result = service.get_current_price('AAPL', use_cache=False)

            assert result is not None
            assert result['price'] == 175.50
            assert result['source'] == 'alpha_vantage'
            mock_alpha_vantage.get_quote.assert_called_once_with('AAPL')

    def test_get_current_price_all_sources_fail(self, service, mock_db, mock_yahoo, mock_alpha_vantage):
        """Test when all data sources fail."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Both APIs fail
        mock_yahoo.get_current_price = Mock(side_effect=Exception("Yahoo error"))
        mock_alpha_vantage.get_quote = Mock(side_effect=Exception("Alpha Vantage error"))

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = None

            service.yahoo = mock_yahoo
            service.alpha_vantage = mock_alpha_vantage

            result = service.get_current_price('INVALID', use_cache=False)

            assert result is None

    def test_get_current_price_prefer_alpha_vantage(self, service, mock_db, mock_alpha_vantage):
        """Test preferring Alpha Vantage over Yahoo."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = None
            MockRepo.create = Mock()

            service.alpha_vantage = mock_alpha_vantage

            result = service.get_current_price('AAPL', use_cache=False, prefer_alpha_vantage=True)

            assert result is not None
            assert result['source'] == 'alpha_vantage'
            mock_alpha_vantage.get_quote.assert_called_once()

    # ========== get_fundamentals tests ==========

    def test_get_fundamentals_from_yahoo(self, service, mock_db, mock_yahoo):
        """Test fetching fundamentals from Yahoo Finance."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = None
            MockRepo.create = Mock()

            service.yahoo = mock_yahoo

            result = service.get_fundamentals('AAPL', use_cache=False)

            assert result is not None
            assert result['sector'] == 'Technology'
            assert result['industry'] == 'Consumer Electronics'
            assert result['source'] == 'yahoo_finance'

    def test_get_fundamentals_from_cache(self, service, mock_db):
        """Test getting fundamentals from cache."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_cached = Mock(spec=MarketDataCache)
        mock_cached.ticker = 'AAPL'
        mock_cached.sector = 'Technology'
        mock_cached.industry = 'Consumer Electronics'
        mock_cached.timestamp = datetime.now()
        # Set other attributes
        for attr in ['price', 'currency', 'change_percent', 'volume', 'market_cap',
                     'pe_ratio', 'dividend_yield', 'beta', 'fifty_two_week_high', 'fifty_two_week_low']:
            setattr(mock_cached, attr, None)

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = mock_cached

            result = service.get_fundamentals('AAPL', use_cache=True)

            assert result is not None
            assert result['sector'] == 'Technology'
            assert result['from_cache'] is True

    def test_get_fundamentals_fallback_to_alpha_vantage(self, service, mock_db, mock_yahoo, mock_alpha_vantage):
        """Test fallback to Alpha Vantage for fundamentals."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Yahoo returns incomplete data (no sector)
        mock_yahoo.get_fundamentals = Mock(return_value={'market_cap': 2700000000000})

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = None
            MockRepo.create = Mock()

            service.yahoo = mock_yahoo
            service.alpha_vantage = mock_alpha_vantage

            result = service.get_fundamentals('AAPL', use_cache=False)

            assert result is not None
            assert result['sector'] == 'Technology'
            assert result['source'] == 'alpha_vantage'

    # ========== batch_update_prices tests ==========

    def test_batch_update_prices_success(self, service, mock_db, mock_yahoo):
        """Test batch updating prices for multiple tickers."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        def mock_get_price(ticker, use_cache=True):
            prices = {
                'AAPL': {'price': 175.50, 'currency': 'USD'},
                'MSFT': {'price': 420.00, 'currency': 'USD'},
                'GOOGL': {'price': 140.00, 'currency': 'USD'}
            }
            return prices.get(ticker)

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = None
            MockRepo.create = Mock()

            with patch.object(service, 'get_current_price', side_effect=mock_get_price):
                result = service.batch_update_prices(['AAPL', 'MSFT', 'GOOGL'])

                assert len(result) == 3
                assert result['AAPL']['price'] == 175.50
                assert result['MSFT']['price'] == 420.00
                assert result['GOOGL']['price'] == 140.00

    def test_batch_update_prices_partial_failure(self, service):
        """Test batch update when some tickers fail."""
        def mock_get_price(ticker, use_cache=True):
            if ticker == 'INVALID':
                raise Exception("Ticker not found")
            return {'price': 100.00, 'currency': 'USD'}

        with patch.object(service, 'get_current_price', side_effect=mock_get_price):
            result = service.batch_update_prices(['AAPL', 'INVALID', 'MSFT'], use_cache=False)

            assert len(result) == 3
            assert result['AAPL'] is not None
            assert result['INVALID'] is None
            assert result['MSFT'] is not None

    # ========== cache management tests ==========

    def test_cache_saves_after_fetch(self, service, mock_db, mock_yahoo):
        """Test that data is cached after successful fetch."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            MockRepo.get_latest.return_value = None
            MockRepo.create = Mock()

            service.yahoo = mock_yahoo

            service.get_current_price('AAPL', use_cache=False)

            # Verify cache was saved
            MockRepo.create.assert_called_once()
            call_kwargs = MockRepo.create.call_args[1]
            assert call_kwargs['ticker'] == 'AAPL'
            assert call_kwargs['price'] == 175.50

    def test_cache_ttl_respected(self, service, mock_db):
        """Test that cache TTL is respected."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Create stale cached data (older than TTL)
        mock_cached = Mock(spec=MarketDataCache)
        mock_cached.timestamp = datetime.now() - timedelta(minutes=20)  # Older than 15 min TTL

        with patch('src.services.market_service.MarketDataRepository') as MockRepo:
            # get_latest should not return stale data (it checks cutoff internally)
            MockRepo.get_latest.return_value = None

            with patch.object(service.yahoo, 'get_current_price') as mock_yahoo_get:
                mock_yahoo_get.return_value = {'price': 175.50, 'currency': 'USD'}

                result = service.get_current_price('AAPL', use_cache=True)

                # Should fetch from API, not cache
                mock_yahoo_get.assert_called_once()

    # ========== get_historical_data tests ==========

    def test_get_historical_data_success(self, service, mock_yahoo):
        """Test fetching historical data."""
        import pandas as pd

        mock_df = pd.DataFrame({
            'Date': pd.date_range('2024-01-01', periods=5),
            'Close': [150, 152, 151, 153, 155],
            'Volume': [1000000, 1100000, 1050000, 1200000, 1150000]
        })
        mock_yahoo.get_historical_prices = Mock(return_value=mock_df)

        service.yahoo = mock_yahoo

        result = service.get_historical_data('AAPL', period='1mo')

        assert result is not None
        assert len(result) == 5
        mock_yahoo.get_historical_prices.assert_called_once()

    def test_get_historical_data_failure(self, service, mock_yahoo):
        """Test historical data fetch failure."""
        mock_yahoo.get_historical_prices = Mock(side_effect=Exception("API error"))
        service.yahoo = mock_yahoo

        with pytest.raises(MarketDataError, match="Failed to fetch historical data"):
            service.get_historical_data('INVALID')

    # ========== enrich_position_data tests ==========

    def test_enrich_position_data_success(self, service, mock_yahoo):
        """Test enriching position with company data."""
        mock_yahoo.get_company_info = Mock(return_value={
            'name': 'Apple Inc.',
            'sector': 'Technology',
            'industry': 'Consumer Electronics',
            'exchange': 'NASDAQ',
            'currency': 'USD',
            'asset_type': 'STOCK'
        })
        service.yahoo = mock_yahoo

        result = service.enrich_position_data('AAPL')

        assert result is not None
        assert result['company_name'] == 'Apple Inc.'
        assert result['sector'] == 'Technology'
        assert result['asset_type'] == 'STOCK'

    def test_enrich_position_data_failure(self, service, mock_yahoo):
        """Test enrich position data when API fails."""
        mock_yahoo.get_company_info = Mock(side_effect=Exception("API error"))
        service.yahoo = mock_yahoo

        result = service.enrich_position_data('INVALID')

        assert result == {}
