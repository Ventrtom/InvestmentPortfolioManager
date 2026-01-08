"""
Unit tests for portfolio LangChain tools.
Tests tool functions with mocked services.
"""

import pytest
from unittest.mock import patch, Mock

from src.tools.portfolio_tools import (
    get_portfolio_summary_tool,
    get_positions_tool,
    calculate_portfolio_metrics_tool
)


@pytest.mark.unit
class TestGetPortfolioSummaryTool:
    """Test get_portfolio_summary_tool with mocked service."""

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.tools.portfolio_tools._portfolio_service') as mock:
            yield mock

    def test_get_portfolio_summary_success(self, mock_portfolio_service):
        """Test successful portfolio summary retrieval."""
        # Mock portfolio service response
        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_value': 15000.00,
            'total_cost': 10000.00,
            'total_unrealized_gain': 5000.00,
            'total_unrealized_gain_percent': 50.0,
            'total_positions': 3,
            'positions': [
                {
                    'ticker': 'AAPL',
                    'quantity': 10.0,
                    'avg_cost_basis': 150.00,
                    'current_price': 175.50,
                    'current_value_base_currency': 1755.00,
                    'unrealized_gain_percent': 17.0
                },
                {
                    'ticker': 'MSFT',
                    'quantity': 5.0,
                    'avg_cost_basis': 380.00,
                    'current_price': 420.00,
                    'current_value_base_currency': 2100.00,
                    'unrealized_gain_percent': 10.5
                }
            ]
        }

        result = get_portfolio_summary_tool.invoke({})

        # Verify result contains expected information
        assert 'Portfolio Summary' in result
        assert '$15000.00' in result
        assert '$10000.00' in result
        assert '$5000.00' in result
        assert '50.00%' in result
        assert 'Number of Positions: 3' in result
        assert 'AAPL' in result
        assert 'MSFT' in result

        mock_portfolio_service.get_portfolio_summary.assert_called_once()

    def test_get_portfolio_summary_empty_portfolio(self, mock_portfolio_service):
        """Test portfolio summary with no positions."""
        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_value': 0.00,
            'total_cost': 0.00,
            'total_unrealized_gain': 0.00,
            'total_unrealized_gain_percent': 0.0,
            'total_positions': 0,
            'positions': []
        }

        result = get_portfolio_summary_tool.invoke({})

        assert 'Portfolio Summary' in result
        assert 'Number of Positions: 0' in result
        assert 'No positions in portfolio' in result

    def test_get_portfolio_summary_error_handling(self, mock_portfolio_service):
        """Test error handling when service fails."""
        mock_portfolio_service.get_portfolio_summary.side_effect = Exception("Database error")

        result = get_portfolio_summary_tool.invoke({})

        assert 'Error getting portfolio summary' in result
        assert 'Database error' in result


@pytest.mark.unit
class TestGetPositionsTool:
    """Test get_positions_tool with mocked service."""

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.tools.portfolio_tools._portfolio_service') as mock:
            yield mock

    def test_get_positions_all(self, mock_portfolio_service):
        """Test getting all positions."""
        mock_portfolio_service.get_portfolio_summary.return_value = {
            'positions': [
                {
                    'ticker': 'AAPL',
                    'quantity': 10.0,
                    'avg_cost_basis': 150.00,
                    'total_cost': 1500.00,
                    'currency': 'USD',
                    'current_price': 175.50,
                    'current_value_base_currency': 1755.00,
                    'unrealized_gain': 255.00,
                    'unrealized_gain_percent': 17.0,
                    'exchange': 'NASDAQ'
                },
                {
                    'ticker': 'MSFT',
                    'quantity': 5.0,
                    'avg_cost_basis': 380.00,
                    'total_cost': 1900.00,
                    'currency': 'USD',
                    'current_price': 420.00,
                    'current_value_base_currency': 2100.00,
                    'unrealized_gain': 200.00,
                    'unrealized_gain_percent': 10.5,
                    'exchange': 'NASDAQ'
                }
            ]
        }

        result = get_positions_tool.invoke({})

        assert 'Found 2 position(s)' in result
        assert 'AAPL' in result
        assert 'MSFT' in result
        assert '10.0 shares' in result
        assert '5.0 shares' in result
        assert 'NASDAQ' in result

    def test_get_positions_specific_ticker(self, mock_portfolio_service):
        """Test getting specific ticker position."""
        mock_portfolio_service.get_portfolio_summary.return_value = {
            'positions': [
                {
                    'ticker': 'AAPL',
                    'quantity': 10.0,
                    'avg_cost_basis': 150.00,
                    'total_cost': 1500.00,
                    'currency': 'USD',
                    'current_price': 175.50,
                    'current_value_base_currency': 1755.00,
                    'unrealized_gain': 255.00,
                    'unrealized_gain_percent': 17.0
                },
                {
                    'ticker': 'MSFT',
                    'quantity': 5.0,
                    'avg_cost_basis': 380.00,
                    'total_cost': 1900.00,
                    'currency': 'USD'
                }
            ]
        }

        result = get_positions_tool.invoke({'ticker': 'AAPL'})

        assert 'Found 1 position(s)' in result
        assert 'AAPL' in result
        assert 'MSFT' not in result
        assert '10.0 shares' in result

    def test_get_positions_ticker_not_found(self, mock_portfolio_service):
        """Test getting position for non-existent ticker."""
        mock_portfolio_service.get_portfolio_summary.return_value = {
            'positions': [
                {'ticker': 'AAPL', 'quantity': 10.0, 'avg_cost_basis': 150.00,
                 'total_cost': 1500.00, 'currency': 'USD'}
            ]
        }

        result = get_positions_tool.invoke({'ticker': 'GOOGL'})

        assert 'No position found for ticker: GOOGL' in result

    def test_get_positions_empty_portfolio(self, mock_portfolio_service):
        """Test getting positions from empty portfolio."""
        mock_portfolio_service.get_portfolio_summary.return_value = {
            'positions': []
        }

        result = get_positions_tool.invoke({})

        assert 'No positions in portfolio' in result

    def test_get_positions_error_handling(self, mock_portfolio_service):
        """Test error handling when service fails."""
        mock_portfolio_service.get_portfolio_summary.side_effect = Exception("Service error")

        result = get_positions_tool.invoke({})

        assert 'Error getting positions' in result
        assert 'Service error' in result


@pytest.mark.unit
class TestCalculatePortfolioMetricsTool:
    """Test calculate_portfolio_metrics_tool with mocked service."""

    @pytest.fixture
    def mock_portfolio_service(self):
        """Mock PortfolioService."""
        with patch('src.tools.portfolio_tools._portfolio_service') as mock:
            yield mock

    def test_calculate_metrics_success(self, mock_portfolio_service):
        """Test successful metrics calculation."""
        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_value': 15000.00,
            'total_cost': 10000.00,
            'total_unrealized_gain': 5000.00,
            'total_unrealized_gain_percent': 50.0,
            'total_positions': 3,
            'positions': [
                {
                    'ticker': 'VTI',
                    'current_value_base_currency': 5000.00
                },
                {
                    'ticker': 'AAPL',
                    'current_value_base_currency': 3000.00
                },
                {
                    'ticker': 'MSFT',
                    'current_value_base_currency': 2000.00
                }
            ]
        }

        result = calculate_portfolio_metrics_tool.invoke({})

        assert 'Portfolio Metrics' in result
        assert 'Performance:' in result
        assert '50.00%' in result
        assert '$5000.00' in result
        assert 'Number of Positions: 3' in result
        assert 'Top Holdings:' in result
        assert 'VTI' in result  # Should be #1 by value
        assert 'AAPL' in result

    def test_calculate_metrics_empty_portfolio(self, mock_portfolio_service):
        """Test metrics calculation for empty portfolio."""
        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_value': 0.00,
            'total_cost': 0.00,
            'total_unrealized_gain': 0.00,
            'total_unrealized_gain_percent': 0.0,
            'total_positions': 0,
            'positions': []
        }

        result = calculate_portfolio_metrics_tool.invoke({})

        assert 'Cannot calculate metrics for empty portfolio' in result

    def test_calculate_metrics_top_5_holdings(self, mock_portfolio_service):
        """Test that only top 5 holdings are shown."""
        positions = [
            {'ticker': f'STOCK{i}', 'current_value_base_currency': 1000.0 * (10 - i)}
            for i in range(10)
        ]

        mock_portfolio_service.get_portfolio_summary.return_value = {
            'total_value': 55000.00,
            'total_cost': 50000.00,
            'total_unrealized_gain': 5000.00,
            'total_unrealized_gain_percent': 10.0,
            'total_positions': 10,
            'positions': positions
        }

        result = calculate_portfolio_metrics_tool.invoke({})

        # Should show top 5
        assert 'STOCK0' in result  # Highest value
        assert 'STOCK4' in result  # 5th highest
        # Should not show beyond top 5
        assert 'STOCK5' not in result
        assert 'STOCK9' not in result

    def test_calculate_metrics_error_handling(self, mock_portfolio_service):
        """Test error handling when service fails."""
        mock_portfolio_service.get_portfolio_summary.side_effect = Exception("Calculation error")

        result = calculate_portfolio_metrics_tool.invoke({})

        assert 'Error calculating portfolio metrics' in result
        assert 'Calculation error' in result
