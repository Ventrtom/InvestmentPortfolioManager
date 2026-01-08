"""
Unit tests for PortfolioService.
Tests portfolio aggregation, valuation, and P&L calculations with mocked dependencies.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session

from src.services.portfolio_service import PortfolioService
from src.data.models import Position, Transaction
from src.utils.exceptions import PortfolioError


@pytest.mark.unit
class TestPortfolioService:
    """Test PortfolioService business logic."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database."""
        db = Mock()
        db.session_scope = MagicMock()
        return db

    @pytest.fixture
    def mock_market_service(self):
        """Create mock MarketService."""
        mock = Mock()

        def mock_get_price(ticker, use_cache=True):
            prices = {
                "AAPL": {"price": 175.50, "currency": "USD", "source": "mock", "timestamp": datetime.now()},
                "MSFT": {"price": 420.00, "currency": "USD", "source": "mock", "timestamp": datetime.now()},
                "VTI": {"price": 220.00, "currency": "USD", "source": "mock", "timestamp": datetime.now()}
            }
            return prices.get(ticker, {"price": 100.0, "currency": "USD", "source": "mock", "timestamp": datetime.now()})

        mock.get_current_price = mock_get_price
        return mock

    @pytest.fixture
    def mock_currency_service(self):
        """Create mock CurrencyService."""
        mock = Mock()
        mock.base_currency = "USD"

        def mock_convert(amount, from_currency, to_currency):
            if from_currency == to_currency:
                return amount
            # Simple mock: EUR to USD = 1.1
            if from_currency == "EUR" and to_currency == "USD":
                return amount * 1.1
            return amount

        mock.convert = mock_convert
        return mock

    @pytest.fixture
    def service(self, mock_db, mock_market_service, mock_currency_service):
        """Create PortfolioService with all dependencies mocked."""
        return PortfolioService(
            db=mock_db,
            market_service=mock_market_service,
            currency_service=mock_currency_service
        )

    @pytest.fixture
    def sample_positions(self):
        """Sample positions for testing."""
        return [
            {
                'id': 1,
                'ticker': 'AAPL',
                'quantity': 10.0,
                'avg_cost_basis': 150.00,
                'total_cost': 1505.00,
                'currency': 'USD',
                'exchange': 'NASDAQ',
                'sector': 'Technology',
                'industry': 'Consumer Electronics',
                'asset_type': 'STOCK',
                'company_name': 'Apple Inc.'
            },
            {
                'id': 2,
                'ticker': 'MSFT',
                'quantity': 5.0,
                'avg_cost_basis': 380.00,
                'total_cost': 1900.00,
                'currency': 'USD',
                'exchange': 'NASDAQ',
                'sector': 'Technology',
                'industry': 'Software',
                'asset_type': 'STOCK',
                'company_name': 'Microsoft Corporation'
            },
            {
                'id': 3,
                'ticker': 'VTI',
                'quantity': 15.0,
                'avg_cost_basis': 200.00,
                'total_cost': 3000.00,
                'currency': 'USD',
                'exchange': 'NYSE',
                'sector': 'Diversified',
                'industry': None,
                'asset_type': 'ETF',
                'company_name': 'Vanguard Total Stock Market ETF'
            }
        ]

    # ========== get_all_positions tests ==========

    def test_get_all_positions_success(self, service, mock_db, sample_positions):
        """Test retrieving all positions successfully."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Create mock ORM objects
        mock_orm_positions = []
        for pos_dict in sample_positions:
            mock_pos = Mock(spec=Position)
            for key, value in pos_dict.items():
                setattr(mock_pos, key, value)
            mock_orm_positions.append(mock_pos)

        with patch('src.services.portfolio_service.PositionRepository') as MockRepo:
            MockRepo.get_all.return_value = mock_orm_positions

            result = service.get_all_positions()

            assert len(result) == 3
            assert result[0]['ticker'] == 'AAPL'
            assert result[1]['ticker'] == 'MSFT'
            assert result[2]['ticker'] == 'VTI'
            assert all(isinstance(pos, dict) for pos in result)

    def test_get_all_positions_empty(self, service, mock_db):
        """Test retrieving positions when portfolio is empty."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.portfolio_service.PositionRepository') as MockRepo:
            MockRepo.get_all.return_value = []

            result = service.get_all_positions()

            assert result == []

    # ========== calculate_position_value tests ==========

    def test_calculate_position_value_with_price(self, service, sample_positions):
        """Test calculating position value with provided price."""
        position = sample_positions[0]  # AAPL

        result = service.calculate_position_value(position, current_price=175.50)

        assert result['ticker'] == 'AAPL'
        assert result['quantity'] == 10.0
        assert result['current_price'] == 175.50
        assert result['current_value'] == 1755.00  # 10 * 175.50
        assert result['current_value_base_currency'] == 1755.00
        assert result['unrealized_gain'] == 250.00  # 1755 - 1505
        assert abs(result['unrealized_gain_percent'] - 16.61) < 0.01  # (250/1505)*100

    def test_calculate_position_value_fetch_price(self, service, sample_positions, mock_market_service):
        """Test calculating position value by fetching price."""
        position = sample_positions[0]  # AAPL

        result = service.calculate_position_value(position)

        assert result['ticker'] == 'AAPL'
        assert result['current_price'] == 175.50  # From mock
        assert result['current_value'] == 1755.00
        assert result['unrealized_gain'] == 250.00

    def test_calculate_position_value_price_fetch_fails(self, service, sample_positions):
        """Test error handling when price fetch fails."""
        position = sample_positions[0]

        with patch.object(service.market_service, 'get_current_price', return_value=None):
            with pytest.raises(PortfolioError, match="Could not fetch price"):
                service.calculate_position_value(position)

    def test_calculate_position_value_negative_pnl(self, service, sample_positions):
        """Test calculating position with negative P&L."""
        position = sample_positions[0]  # AAPL

        result = service.calculate_position_value(position, current_price=140.00)

        assert result['current_value'] == 1400.00  # 10 * 140
        assert result['unrealized_gain'] == -105.00  # 1400 - 1505
        assert result['unrealized_gain_percent'] < 0

    def test_calculate_position_value_zero_cost(self, service):
        """Test calculating position value with zero cost (edge case)."""
        position = {
            'ticker': 'FREE',
            'quantity': 100.0,
            'avg_cost_basis': 0.0,
            'total_cost': 0.0,
            'currency': 'USD',
            'sector': 'Test',
            'asset_type': 'STOCK'
        }

        result = service.calculate_position_value(position, current_price=10.00)

        assert result['unrealized_gain'] == 1000.00
        assert result['unrealized_gain_percent'] == 0.0  # Avoid division by zero

    # ========== get_portfolio_summary tests ==========

    def test_get_portfolio_summary_success(self, service, sample_positions):
        """Test getting complete portfolio summary."""
        with patch.object(service, 'get_all_positions', return_value=sample_positions):
            with patch.object(service, 'calculate_position_value') as mock_calc:
                # Mock calculated values
                mock_calc.side_effect = [
                    {
                        'ticker': 'AAPL',
                        'current_value_base_currency': 1755.00,
                        'unrealized_gain': 250.00,
                        'unrealized_gain_percent': 16.61
                    },
                    {
                        'ticker': 'MSFT',
                        'current_value_base_currency': 2100.00,
                        'unrealized_gain': 200.00,
                        'unrealized_gain_percent': 10.53
                    },
                    {
                        'ticker': 'VTI',
                        'current_value_base_currency': 3300.00,
                        'unrealized_gain': 300.00,
                        'unrealized_gain_percent': 10.00
                    }
                ]

                result = service.get_portfolio_summary()

                assert result['total_positions'] == 3
                assert result['total_value'] == 7155.00
                assert result['total_cost'] == 6405.00  # 1505 + 1900 + 3000
                assert result['total_unrealized_gain'] == 750.00
                assert abs(result['total_unrealized_gain_percent'] - 11.71) < 0.01
                assert len(result['positions']) == 3
                assert result['base_currency'] == 'USD'

    def test_get_portfolio_summary_empty(self, service):
        """Test portfolio summary when no positions exist."""
        with patch.object(service, 'get_all_positions', return_value=[]):
            result = service.get_portfolio_summary()

            assert result['total_positions'] == 0
            assert result['total_value'] == 0.0
            assert result['total_cost'] == 0.0
            assert result['total_unrealized_gain'] == 0.0
            assert result['total_unrealized_gain_percent'] == 0.0
            assert result['positions'] == []

    def test_get_portfolio_summary_sorted_by_value(self, service, sample_positions):
        """Test that portfolio summary sorts positions by value (descending)."""
        with patch.object(service, 'get_all_positions', return_value=sample_positions):
            with patch.object(service, 'calculate_position_value') as mock_calc:
                mock_calc.side_effect = [
                    {'ticker': 'AAPL', 'current_value_base_currency': 1000.00},
                    {'ticker': 'MSFT', 'current_value_base_currency': 3000.00},
                    {'ticker': 'VTI', 'current_value_base_currency': 2000.00}
                ]

                result = service.get_portfolio_summary()

                # Should be sorted: MSFT (3000) > VTI (2000) > AAPL (1000)
                assert result['positions'][0]['ticker'] == 'MSFT'
                assert result['positions'][1]['ticker'] == 'VTI'
                assert result['positions'][2]['ticker'] == 'AAPL'

    def test_get_portfolio_summary_skips_failed_positions(self, service, sample_positions):
        """Test that portfolio summary skips positions that fail to calculate."""
        with patch.object(service, 'get_all_positions', return_value=sample_positions):
            with patch.object(service, 'calculate_position_value') as mock_calc:
                # First position fails, others succeed
                mock_calc.side_effect = [
                    PortfolioError("API failure"),
                    {'ticker': 'MSFT', 'current_value_base_currency': 2100.00},
                    {'ticker': 'VTI', 'current_value_base_currency': 3300.00}
                ]

                result = service.get_portfolio_summary()

                # Should only include 2 successful positions
                assert result['total_positions'] == 2
                assert len(result['positions']) == 2

    # ========== get_sector_allocation tests ==========

    def test_get_sector_allocation_success(self, service):
        """Test calculating sector allocation."""
        mock_summary = {
            'total_value': 7155.00,
            'positions': [
                {'sector': 'Technology', 'current_value_base_currency': 3855.00},  # AAPL + MSFT
                {'sector': 'Technology', 'current_value_base_currency': 0.00},  # Duplicate merged
                {'sector': 'Diversified', 'current_value_base_currency': 3300.00}   # VTI
            ]
        }

        with patch.object(service, 'get_portfolio_summary', return_value=mock_summary):
            result = service.get_sector_allocation()

            assert 'Technology' in result
            assert 'Diversified' in result
            assert abs(result['Technology'] - 53.88) < 0.1  # (3855/7155)*100
            assert abs(result['Diversified'] - 46.12) < 0.1  # (3300/7155)*100

    def test_get_sector_allocation_empty_portfolio(self, service):
        """Test sector allocation with empty portfolio."""
        mock_summary = {
            'total_value': 0.0,
            'positions': []
        }

        with patch.object(service, 'get_portfolio_summary', return_value=mock_summary):
            result = service.get_sector_allocation()

            assert result == {}

    def test_get_sector_allocation_sorted(self, service):
        """Test that sector allocation is sorted by percentage (descending)."""
        mock_summary = {
            'total_value': 10000.00,
            'positions': [
                {'sector': 'Technology', 'current_value_base_currency': 3000.00},
                {'sector': 'Healthcare', 'current_value_base_currency': 5000.00},
                {'sector': 'Finance', 'current_value_base_currency': 2000.00}
            ]
        }

        with patch.object(service, 'get_portfolio_summary', return_value=mock_summary):
            result = service.get_sector_allocation()

            sectors = list(result.keys())
            assert sectors[0] == 'Healthcare'  # 50%
            assert sectors[1] == 'Technology'  # 30%
            assert sectors[2] == 'Finance'     # 20%

    # ========== get_asset_allocation tests ==========

    def test_get_asset_allocation_success(self, service):
        """Test calculating asset allocation."""
        mock_summary = {
            'total_value': 7155.00,
            'positions': [
                {'asset_type': 'STOCK', 'current_value_base_currency': 1755.00},
                {'asset_type': 'STOCK', 'current_value_base_currency': 2100.00},
                {'asset_type': 'ETF', 'current_value_base_currency': 3300.00}
            ]
        }

        with patch.object(service, 'get_portfolio_summary', return_value=mock_summary):
            result = service.get_asset_allocation()

            assert 'STOCK' in result
            assert 'ETF' in result
            assert abs(result['STOCK'] - 53.88) < 0.1  # (3855/7155)*100
            assert abs(result['ETF'] - 46.12) < 0.1    # (3300/7155)*100

    def test_get_asset_allocation_empty(self, service):
        """Test asset allocation with empty portfolio."""
        mock_summary = {
            'total_value': 0.0,
            'positions': []
        }

        with patch.object(service, 'get_portfolio_summary', return_value=mock_summary):
            result = service.get_asset_allocation()

            assert result == {}

    # ========== get_top_holdings tests ==========

    def test_get_top_holdings_default_limit(self, service):
        """Test getting top holdings with default limit."""
        mock_summary = {
            'positions': [
                {'ticker': 'MSFT', 'current_value_base_currency': 3000.00},
                {'ticker': 'AAPL', 'current_value_base_currency': 2000.00},
                {'ticker': 'VTI', 'current_value_base_currency': 1000.00}
            ]
        }

        with patch.object(service, 'get_portfolio_summary', return_value=mock_summary):
            result = service.get_top_holdings()

            assert len(result) == 3
            assert result[0]['ticker'] == 'MSFT'

    def test_get_top_holdings_custom_limit(self, service):
        """Test getting top holdings with custom limit."""
        positions = [{'ticker': f'STOCK{i}', 'current_value_base_currency': 1000.0 - i*10} for i in range(15)]
        mock_summary = {'positions': positions}

        with patch.object(service, 'get_portfolio_summary', return_value=mock_summary):
            result = service.get_top_holdings(limit=5)

            assert len(result) == 5

    # ========== calculate_realized_gains tests ==========

    def test_calculate_realized_gains_success(self, service, mock_db):
        """Test calculating realized gains from sell transactions."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        # Mock sell transactions
        mock_sell1 = Mock(spec=Transaction)
        mock_sell1.ticker = 'AAPL'
        mock_sell1.quantity = 5.0
        mock_sell1.price = 170.00
        mock_sell1.fees = 2.00

        mock_sell2 = Mock(spec=Transaction)
        mock_sell2.ticker = 'AAPL'
        mock_sell2.quantity = 3.0
        mock_sell2.price = 180.00
        mock_sell2.fees = 1.50

        # Mock position for cost basis
        mock_position = Mock(spec=Position)
        mock_position.ticker = 'AAPL'
        mock_position.avg_cost_basis = 150.00

        with patch('src.services.portfolio_service.TransactionRepository') as MockTxnRepo:
            with patch('src.services.portfolio_service.PositionRepository') as MockPosRepo:
                MockTxnRepo.get_all.return_value = [mock_sell1, mock_sell2]
                MockPosRepo.get_by_ticker.return_value = mock_position

                result = service.calculate_realized_gains()

                # Proceeds: (5*170 - 2) + (3*180 - 1.5) = 848 + 538.5 = 1386.5
                # Cost basis: (5*150) + (3*150) = 750 + 450 = 1200
                # Realized gain: 1386.5 - 1200 = 186.5
                assert result['total_proceeds'] == 1386.50
                assert result['total_cost_basis'] == 1200.00
                assert result['realized_gain'] == 186.50
                assert abs(result['realized_gain_percent'] - 15.54) < 0.01

    def test_calculate_realized_gains_no_sells(self, service, mock_db):
        """Test calculating realized gains when no sell transactions exist."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.portfolio_service.TransactionRepository') as MockRepo:
            MockRepo.get_all.return_value = []

            result = service.calculate_realized_gains()

            assert result['total_proceeds'] == 0.0
            assert result['total_cost_basis'] == 0.0
            assert result['realized_gain'] == 0.0
            assert result['number_of_sells'] == 0

    def test_calculate_realized_gains_filtered_by_ticker(self, service, mock_db):
        """Test calculating realized gains filtered by ticker."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.portfolio_service.TransactionRepository') as MockRepo:
            MockRepo.get_all.return_value = []

            service.calculate_realized_gains(ticker='AAPL')

            # Verify filter was passed to repository
            MockRepo.get_all.assert_called_once()
            call_kwargs = MockRepo.get_all.call_args[1]
            assert call_kwargs['ticker'] == 'AAPL'
            assert call_kwargs['transaction_type'] == 'SELL'

    # ========== get_position_by_ticker tests ==========

    def test_get_position_by_ticker_exists(self, service, mock_db):
        """Test getting position by ticker when it exists."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        mock_position = Mock(spec=Position)
        mock_position.ticker = 'AAPL'

        with patch('src.services.portfolio_service.PositionRepository') as MockRepo:
            MockRepo.get_by_ticker.return_value = mock_position

            result = service.get_position_by_ticker('AAPL')

            assert result is not None
            assert result.ticker == 'AAPL'

    def test_get_position_by_ticker_not_exists(self, service, mock_db):
        """Test getting position by ticker when it doesn't exist."""
        mock_session = Mock(spec=Session)
        mock_db.session_scope.return_value.__enter__.return_value = mock_session

        with patch('src.services.portfolio_service.PositionRepository') as MockRepo:
            MockRepo.get_by_ticker.return_value = None

            result = service.get_position_by_ticker('UNKNOWN')

            assert result is None
