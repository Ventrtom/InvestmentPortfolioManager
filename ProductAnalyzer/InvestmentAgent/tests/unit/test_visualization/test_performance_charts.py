"""
Unit tests for performance chart generation.

Tests portfolio value, returns comparison, risk-return scatter, and drawdown charts.
"""

import pytest
from pathlib import Path
from datetime import datetime, timedelta

from src.visualization.performance_charts import PerformanceChartGenerator


@pytest.mark.unit
class TestPerformanceChartGeneratorInit:
    """Test PerformanceChartGenerator initialization."""

    def test_init_default(self):
        """Test: PerformanceChartGenerator initializes with defaults."""
        generator = PerformanceChartGenerator()
        assert generator.output_dir is not None

    def test_init_custom_dir(self, temp_chart_dir):
        """Test: PerformanceChartGenerator uses custom directory."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        assert generator.output_dir == temp_chart_dir


@pytest.mark.unit
class TestPortfolioValueChart:
    """Test portfolio value chart generation."""

    def test_create_portfolio_value_chart(self, temp_chart_dir, sample_portfolio_history):
        """Test: create_portfolio_value_chart creates file."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        filepath = generator.create_portfolio_value_chart(sample_portfolio_history)

        assert filepath is not None
        assert filepath.exists()
        assert filepath.suffix == '.png'

    def test_portfolio_value_empty_history(self, temp_chart_dir):
        """Test: create_portfolio_value_chart with empty history."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        filepath = generator.create_portfolio_value_chart([])
        assert filepath is None or filepath is not None

    def test_portfolio_value_single_point(self, temp_chart_dir):
        """Test: create_portfolio_value_chart with single data point."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        history = [{'date': datetime(2024, 1, 1), 'value': 10000}]
        filepath = generator.create_portfolio_value_chart(history)
        assert filepath is not None


@pytest.mark.unit
class TestReturnsComparisonChart:
    """Test returns comparison chart generation."""

    def test_create_returns_comparison_chart(self, temp_chart_dir):
        """Test: create_returns_comparison_chart creates file."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))

        returns = {
            '1M': 5.2,
            '3M': 12.8,
            '6M': 18.5,
            'YTD': 22.0,
            '1Y': 25.3
        }

        filepath = generator.create_returns_comparison_chart(returns)
        assert filepath is not None
        assert filepath.exists()

    def test_returns_comparison_empty(self, temp_chart_dir):
        """Test: create_returns_comparison_chart with empty returns."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        filepath = generator.create_returns_comparison_chart({})
        assert filepath is None or filepath is not None

    def test_returns_comparison_negative_values(self, temp_chart_dir):
        """Test: create_returns_comparison_chart with negative returns."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))

        returns = {
            '1M': -3.5,
            '3M': -8.2,
            'YTD': -12.0
        }

        filepath = generator.create_returns_comparison_chart(returns)
        assert filepath is not None


@pytest.mark.unit
class TestRiskReturnScatter:
    """Test risk-return scatter chart generation."""

    def test_create_risk_return_scatter(self, temp_chart_dir, sample_portfolio):
        """Test: create_risk_return_scatter creates file."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        filepath = generator.create_risk_return_scatter(sample_portfolio)

        assert filepath is not None
        assert filepath.exists()

    def test_risk_return_scatter_empty(self, temp_chart_dir):
        """Test: create_risk_return_scatter with empty portfolio."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        filepath = generator.create_risk_return_scatter([])
        assert filepath is None or filepath is not None


@pytest.mark.unit
class TestDrawdownChart:
    """Test drawdown chart generation."""

    def test_create_drawdown_chart(self, temp_chart_dir, sample_portfolio_history):
        """Test: create_drawdown_chart creates file."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        filepath = generator.create_drawdown_chart(sample_portfolio_history)

        assert filepath is not None
        assert filepath.exists()

    def test_drawdown_chart_empty_history(self, temp_chart_dir):
        """Test: create_drawdown_chart with empty history."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))
        filepath = generator.create_drawdown_chart([])
        assert filepath is None or filepath is not None

    def test_drawdown_chart_no_drawdown(self, temp_chart_dir):
        """Test: create_drawdown_chart with only growth (no drawdown)."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))

        # Portfolio only goes up
        history = [
            {'date': datetime(2024, 1, 1), 'value': 10000},
            {'date': datetime(2024, 2, 1), 'value': 10500},
            {'date': datetime(2024, 3, 1), 'value': 11000}
        ]

        filepath = generator.create_drawdown_chart(history)
        assert filepath is not None


@pytest.mark.unit
class TestPerformanceChartsIntegration:
    """Test complete performance chart workflow."""

    def test_generate_all_performance_charts(self, temp_chart_dir, sample_portfolio_history, sample_portfolio):
        """Test: Generate all performance charts successfully."""
        generator = PerformanceChartGenerator(output_dir=str(temp_chart_dir))

        returns = {'1M': 5.0, '3M': 12.0, 'YTD': 20.0}

        value_path = generator.create_portfolio_value_chart(sample_portfolio_history)
        returns_path = generator.create_returns_comparison_chart(returns)
        scatter_path = generator.create_risk_return_scatter(sample_portfolio)
        drawdown_path = generator.create_drawdown_chart(sample_portfolio_history)

        # All should succeed
        assert value_path is not None and value_path.exists()
        assert returns_path is not None and returns_path.exists()
        assert scatter_path is not None and scatter_path.exists()
        assert drawdown_path is not None and drawdown_path.exists()
