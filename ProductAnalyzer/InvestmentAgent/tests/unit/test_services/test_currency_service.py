"""
Unit tests for CurrencyService.
Tests currency conversion with caching and fallback rates.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session

from src.services.currency_service import CurrencyService
from src.data.models import CurrencyRate
from src.utils.exceptions import CurrencyConversionError


@pytest.mark.unit
class TestCurrencyService:
    """Test CurrencyService currency conversion logic."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database."""
        db = Mock()
        db.session_scope = MagicMock()
        return db

    @pytest.fixture
    def mock_alpha_vantage(self):
        """Create mock Alpha Vantage client."""
        mock = Mock()
        mock.get_exchange_rate = Mock(return_value={
            'exchange_rate': 1.1,
            'from_currency': 'EUR',
            'to_currency': 'USD'
        })
        return mock

    @pytest.fixture
    def service(self, mock_db):
        """Create CurrencyService with mocked database."""
        with patch('src.services.currency_service.AlphaVantageClient'):
            return CurrencyService(db=mock_db, base_currency='USD')

    # ========== convert tests ==========

    def test_convert_same_currency(self, service):
        """Test converting same currency returns original amount."""
        result = service.convert(100.00, 'USD', 'USD')
        assert result == 100.00

    def test_convert_success_with_api(self, service, mock_db, mock_alpha_vantage):
        """Test successful conversion using API rate."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        service.alpha_vantage = mock_alpha_vantage

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = None  # No cache
            MockRepo.create = Mock()

            result = service.convert(100.00, 'EUR', 'USD', use_cache=False)

            assert abs(result - 110.00) < 0.01  # 100 * 1.1
            mock_alpha_vantage.get_exchange_rate.assert_called_once_with('EUR', 'USD')

    def test_convert_from_cache(self, service, mock_db):
        """Test conversion using cached rate."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Mock cached rate
        mock_rate = Mock(spec=CurrencyRate)
        mock_rate.rate = 1.15

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = mock_rate

            result = service.convert(100.00, 'EUR', 'USD', use_cache=True)

            assert abs(result - 115.00) < 0.01  # 100 * 1.15
            MockRepo.get_latest.assert_called_once()

    def test_convert_with_fallback_rate(self, service, mock_db, mock_alpha_vantage):
        """Test conversion using fallback rate when API fails."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # API fails
        mock_alpha_vantage.get_exchange_rate = Mock(side_effect=Exception("API error"))
        service.alpha_vantage = mock_alpha_vantage

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = None

            result = service.convert(100.00, 'USD', 'EUR', use_cache=False)

            # Should use fallback rate (0.85)
            assert result == 85.00  # 100 * 0.85

    def test_convert_no_rate_available(self, service, mock_db, mock_alpha_vantage):
        """Test conversion failure when no rate is available."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # API fails
        mock_alpha_vantage.get_exchange_rate = Mock(side_effect=Exception("API error"))
        service.alpha_vantage = mock_alpha_vantage

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = None

            with pytest.raises(CurrencyConversionError, match="Failed to convert"):
                # Use unsupported currency pair with no fallback
                service.convert(100.00, 'USD', 'JPY', use_cache=False)

    # ========== get_exchange_rate tests ==========

    def test_get_exchange_rate_same_currency(self, service):
        """Test getting exchange rate for same currency."""
        rate = service.get_exchange_rate('USD', 'USD')
        assert rate == 1.0

    def test_get_exchange_rate_from_api(self, service, mock_db, mock_alpha_vantage):
        """Test getting exchange rate from API."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        service.alpha_vantage = mock_alpha_vantage

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = None
            MockRepo.create = Mock()

            rate = service.get_exchange_rate('EUR', 'USD', use_cache=False)

            assert rate == 1.1
            # Verify rate was saved to cache
            MockRepo.create.assert_called_once()

    def test_get_exchange_rate_from_cache(self, service, mock_db):
        """Test getting exchange rate from cache."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_rate = Mock(spec=CurrencyRate)
        mock_rate.rate = 1.12

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = mock_rate

            rate = service.get_exchange_rate('EUR', 'USD', use_cache=True)

            assert rate == 1.12

    def test_get_exchange_rate_fallback_direct(self, service, mock_db, mock_alpha_vantage):
        """Test fallback to hardcoded rate (direct lookup)."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_alpha_vantage.get_exchange_rate = Mock(side_effect=Exception("API error"))
        service.alpha_vantage = mock_alpha_vantage

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = None

            rate = service.get_exchange_rate('USD', 'EUR', use_cache=False)

            assert rate == 0.85  # Direct fallback rate

    def test_get_exchange_rate_fallback_inverse(self, service, mock_db, mock_alpha_vantage):
        """Test fallback using inverse rate."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_alpha_vantage.get_exchange_rate = Mock(side_effect=Exception("API error"))
        service.alpha_vantage = mock_alpha_vantage

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = None

            rate = service.get_exchange_rate('EUR', 'USD', use_cache=False)

            # Should calculate inverse of USD->EUR (1 / 0.85)
            assert abs(rate - 1.176470) < 0.01

    def test_get_exchange_rate_fallback_via_usd(self, service, mock_db, mock_alpha_vantage):
        """Test fallback using USD as intermediary."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_alpha_vantage.get_exchange_rate = Mock(side_effect=Exception("API error"))
        service.alpha_vantage = mock_alpha_vantage

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = None

            rate = service.get_exchange_rate('EUR', 'GBP', use_cache=False)

            # Should use EUR->USD (1.18) * USD->GBP (0.73)
            assert abs(rate - 0.86) < 0.01

    def test_get_exchange_rate_historical(self, service, mock_db):
        """Test getting historical exchange rate."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        historical_date = datetime(2024, 1, 1)
        mock_rate = Mock(spec=CurrencyRate)
        mock_rate.rate = 1.08

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_by_date.return_value = mock_rate

            rate = service.get_exchange_rate('EUR', 'USD', date=historical_date)

            assert rate == 1.08
            MockRepo.get_by_date.assert_called_once()

    # ========== normalize_to_base tests ==========

    def test_normalize_to_base_same_currency(self, service):
        """Test normalizing amount already in base currency."""
        result = service.normalize_to_base(100.00, 'USD')
        assert result == 100.00

    def test_normalize_to_base_conversion(self, service, mock_db):
        """Test normalizing amount to base currency."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_rate = Mock(spec=CurrencyRate)
        mock_rate.rate = 1.15

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = mock_rate

            result = service.normalize_to_base(100.00, 'EUR')

            assert abs(result - 115.00) < 0.01

    # ========== convert_portfolio_values tests ==========

    def test_convert_portfolio_values_single_currency(self, service):
        """Test converting portfolio values when all in base currency."""
        values = {'USD': 10000.00}

        result = service.convert_portfolio_values(values)

        assert result == {'USD': 10000.00}

    def test_convert_portfolio_values_multiple_currencies(self, service, mock_db):
        """Test converting portfolio with multiple currencies."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        values = {
            'USD': 5000.00,
            'EUR': 3000.00,
            'GBP': 2000.00
        }

        def mock_get_rate(session, from_curr, to_curr, cutoff):
            rates = {
                ('EUR', 'USD'): 1.15,
                ('GBP', 'USD'): 1.35
            }
            if (from_curr, to_curr) in rates:
                mock_rate = Mock(spec=CurrencyRate)
                mock_rate.rate = rates[(from_curr, to_curr)]
                return mock_rate
            return None

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.side_effect = mock_get_rate

            result = service.convert_portfolio_values(values)

            assert result['USD'] == 5000.00  # No conversion
            assert abs(result['EUR'] - 3450.00) < 0.01  # 3000 * 1.15
            assert abs(result['GBP'] - 2700.00) < 0.01  # 2000 * 1.35

    def test_convert_portfolio_values_conversion_failure(self, service, mock_db, mock_alpha_vantage):
        """Test portfolio conversion when some currencies fail."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        values = {
            'USD': 5000.00,
            'JPY': 100000.00  # Unsupported, will fail
        }

        mock_alpha_vantage.get_exchange_rate = Mock(side_effect=Exception("API error"))
        service.alpha_vantage = mock_alpha_vantage

        with patch('src.services.currency_service.CurrencyRateRepository') as MockRepo:
            MockRepo.get_latest.return_value = None

            result = service.convert_portfolio_values(values)

            assert result['USD'] == 5000.00
            assert result['JPY'] == 0.0  # Failed, should be 0

    # ========== utility methods tests ==========

    def test_get_supported_currencies(self, service):
        """Test getting list of supported currencies."""
        currencies = service.get_supported_currencies()

        assert isinstance(currencies, list)
        assert 'USD' in currencies
        assert 'EUR' in currencies
        assert 'GBP' in currencies
        assert 'CZK' in currencies

    def test_fallback_rate_direct_lookup(self, service):
        """Test fallback rate direct lookup."""
        rate = service._get_fallback_rate('USD', 'EUR')
        assert rate == 0.85

    def test_fallback_rate_inverse_lookup(self, service):
        """Test fallback rate inverse calculation."""
        rate = service._get_fallback_rate('EUR', 'USD')
        # Should be 1 / 0.85
        assert abs(rate - 1.176470) < 0.01

    def test_fallback_rate_via_usd(self, service):
        """Test fallback rate calculation via USD intermediary."""
        rate = service._get_fallback_rate('EUR', 'GBP')
        # Should be EUR->USD (1.18) * USD->GBP (0.73)
        assert abs(rate - 0.8614) < 0.01

    def test_fallback_rate_not_found(self, service):
        """Test fallback rate returns None for unsupported pair."""
        rate = service._get_fallback_rate('USD', 'JPY')
        assert rate is None
