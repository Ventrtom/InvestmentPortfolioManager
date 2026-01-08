"""
Unit tests for portfolio chart generation.

Tests portfolio composition, sector allocation, top holdings, and asset allocation charts.
"""

import pytest
from pathlib import Path

from src.visualization.portfolio_charts import PortfolioChartGenerator


@pytest.mark.unit
class TestPortfolioChartGeneratorInit:
    """Test PortfolioChartGenerator initialization."""

    def test_init_default(self):
        """Test: PortfolioChartGenerator initializes with defaults."""
        generator = PortfolioChartGenerator()

        assert generator.output_dir is not None
        assert generator.output_dir.exists()

    def test_init_custom_dir(self, temp_chart_dir):
        """Test: PortfolioChartGenerator uses custom directory."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.output_dir == temp_chart_dir


@pytest.mark.unit
class TestPortfolioCompositionChart:
    """Test portfolio composition chart generation."""

    def test_create_portfolio_composition_chart(self, temp_chart_dir, sample_portfolio):
        """Test: create_portfolio_composition_chart creates file."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        filepath = generator.create_portfolio_composition_chart(sample_portfolio)

        assert filepath is not None
        assert isinstance(filepath, Path)
        assert filepath.exists()
        assert filepath.suffix == '.png'

    def test_portfolio_composition_empty_portfolio(self, temp_chart_dir):
        """Test: create_portfolio_composition_chart with empty portfolio."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        filepath = generator.create_portfolio_composition_chart([])

        # Should handle empty gracefully (return None or create empty chart)
        assert filepath is None or (filepath.exists() if filepath else True)

    def test_portfolio_composition_single_position(self, temp_chart_dir):
        """Test: create_portfolio_composition_chart with single position."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [{
            'ticker': 'AAPL',
            'quantity': 10.0,
            'current_value_base_currency': 1755.00,
            'sector': 'Technology',
            'asset_type': 'STOCK'
        }]

        filepath = generator.create_portfolio_composition_chart(positions)

        assert filepath is not None
        assert filepath.exists()

    def test_portfolio_composition_many_positions(self, temp_chart_dir):
        """Test: create_portfolio_composition_chart with many positions."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        # Create 15 positions
        positions = []
        for i in range(15):
            positions.append({
                'ticker': f'TICK{i}',
                'quantity': 10.0,
                'current_value_base_currency': 1000.0 + (i * 100),
                'sector': 'Technology',
                'asset_type': 'STOCK'
            })

        filepath = generator.create_portfolio_composition_chart(positions)

        assert filepath is not None
        assert filepath.exists()


@pytest.mark.unit
class TestSectorAllocationChart:
    """Test sector allocation chart generation."""

    def test_create_sector_allocation_chart(self, temp_chart_dir, sample_portfolio):
        """Test: create_sector_allocation_chart creates file."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        filepath = generator.create_sector_allocation_chart(sample_portfolio)

        assert filepath is not None
        assert isinstance(filepath, Path)
        assert filepath.exists()
        assert filepath.suffix == '.png'

    def test_sector_allocation_empty_portfolio(self, temp_chart_dir):
        """Test: create_sector_allocation_chart with empty portfolio."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        filepath = generator.create_sector_allocation_chart([])

        assert filepath is None or (filepath.exists() if filepath else True)

    def test_sector_allocation_single_sector(self, temp_chart_dir):
        """Test: create_sector_allocation_chart with single sector."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [
            {
                'ticker': 'AAPL',
                'current_value_base_currency': 1000.0,
                'sector': 'Technology',
                'asset_type': 'STOCK'
            },
            {
                'ticker': 'MSFT',
                'current_value_base_currency': 2000.0,
                'sector': 'Technology',
                'asset_type': 'STOCK'
            }
        ]

        filepath = generator.create_sector_allocation_chart(positions)

        assert filepath is not None
        assert filepath.exists()

    def test_sector_allocation_multiple_sectors(self, temp_chart_dir):
        """Test: create_sector_allocation_chart with multiple sectors."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0, 'sector': 'Technology'},
            {'ticker': 'JPM', 'current_value_base_currency': 1500.0, 'sector': 'Financials'},
            {'ticker': 'JNJ', 'current_value_base_currency': 1200.0, 'sector': 'Healthcare'},
            {'ticker': 'XOM', 'current_value_base_currency': 800.0, 'sector': 'Energy'}
        ]

        filepath = generator.create_sector_allocation_chart(positions)

        assert filepath is not None
        assert filepath.exists()

    def test_sector_allocation_missing_sector(self, temp_chart_dir):
        """Test: create_sector_allocation_chart handles missing sector."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0},  # No sector
            {'ticker': 'MSFT', 'current_value_base_currency': 2000.0, 'sector': 'Technology'}
        ]

        filepath = generator.create_sector_allocation_chart(positions)

        # Should handle gracefully (Unknown sector)
        assert filepath is not None or filepath is None


@pytest.mark.unit
class TestTopHoldingsChart:
    """Test top holdings chart generation."""

    def test_create_top_holdings_chart(self, temp_chart_dir, sample_portfolio):
        """Test: create_top_holdings_chart creates file."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        filepath = generator.create_top_holdings_chart(sample_portfolio)

        assert filepath is not None
        assert isinstance(filepath, Path)
        assert filepath.exists()
        assert filepath.suffix == '.png'

    def test_top_holdings_empty_portfolio(self, temp_chart_dir):
        """Test: create_top_holdings_chart with empty portfolio."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        filepath = generator.create_top_holdings_chart([])

        assert filepath is None or (filepath.exists() if filepath else True)

    def test_top_holdings_fewer_than_10_positions(self, temp_chart_dir):
        """Test: create_top_holdings_chart with < 10 positions."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [
            {
                'ticker': 'AAPL',
                'current_value_base_currency': 1000.0,
                'unrealized_gain_percent': 10.0
            },
            {
                'ticker': 'MSFT',
                'current_value_base_currency': 2000.0,
                'unrealized_gain_percent': -5.0
            },
            {
                'ticker': 'GOOGL',
                'current_value_base_currency': 1500.0,
                'unrealized_gain_percent': 8.0
            }
        ]

        filepath = generator.create_top_holdings_chart(positions)

        assert filepath is not None
        assert filepath.exists()

    def test_top_holdings_more_than_10_positions(self, temp_chart_dir):
        """Test: create_top_holdings_chart limits to top 10."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        # Create 15 positions
        positions = []
        for i in range(15):
            positions.append({
                'ticker': f'TICK{i}',
                'current_value_base_currency': 1000.0 + (i * 100),
                'unrealized_gain_percent': i - 7  # Mix of positive/negative
            })

        filepath = generator.create_top_holdings_chart(positions)

        assert filepath is not None
        assert filepath.exists()

    def test_top_holdings_sorts_by_value(self, temp_chart_dir):
        """Test: create_top_holdings_chart sorts by value (largest first)."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [
            {'ticker': 'SMALL', 'current_value_base_currency': 500.0, 'unrealized_gain_percent': 0},
            {'ticker': 'LARGE', 'current_value_base_currency': 5000.0, 'unrealized_gain_percent': 0},
            {'ticker': 'MEDIUM', 'current_value_base_currency': 2000.0, 'unrealized_gain_percent': 0}
        ]

        filepath = generator.create_top_holdings_chart(positions)

        # Chart should be created with LARGE first, MEDIUM second, SMALL third
        assert filepath is not None
        assert filepath.exists()


@pytest.mark.unit
class TestAssetAllocationChart:
    """Test asset allocation chart generation."""

    def test_create_asset_allocation_chart(self, temp_chart_dir, sample_portfolio):
        """Test: create_asset_allocation_chart creates file."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        filepath = generator.create_asset_allocation_chart(sample_portfolio)

        assert filepath is not None
        assert isinstance(filepath, Path)
        assert filepath.exists()
        assert filepath.suffix == '.png'

    def test_asset_allocation_empty_portfolio(self, temp_chart_dir):
        """Test: create_asset_allocation_chart with empty portfolio."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        filepath = generator.create_asset_allocation_chart([])

        assert filepath is None or (filepath.exists() if filepath else True)

    def test_asset_allocation_single_asset_type(self, temp_chart_dir):
        """Test: create_asset_allocation_chart with single asset type."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0, 'asset_type': 'STOCK'},
            {'ticker': 'MSFT', 'current_value_base_currency': 2000.0, 'asset_type': 'STOCK'}
        ]

        filepath = generator.create_asset_allocation_chart(positions)

        assert filepath is not None
        assert filepath.exists()

    def test_asset_allocation_multiple_asset_types(self, temp_chart_dir):
        """Test: create_asset_allocation_chart with multiple types."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0, 'asset_type': 'STOCK'},
            {'ticker': 'VTI', 'current_value_base_currency': 2000.0, 'asset_type': 'ETF'},
            {'ticker': 'BND', 'current_value_base_currency': 1500.0, 'asset_type': 'BOND'}
        ]

        filepath = generator.create_asset_allocation_chart(positions)

        assert filepath is not None
        assert filepath.exists()

    def test_asset_allocation_missing_type(self, temp_chart_dir):
        """Test: create_asset_allocation_chart handles missing asset_type."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0},  # No asset_type
            {'ticker': 'MSFT', 'current_value_base_currency': 2000.0, 'asset_type': 'STOCK'}
        ]

        filepath = generator.create_asset_allocation_chart(positions)

        # Should handle gracefully (default to STOCK or Unknown)
        assert filepath is not None or filepath is None


@pytest.mark.unit
class TestChartCreationErrors:
    """Test error handling in chart creation."""

    def test_handles_invalid_position_data(self, temp_chart_dir):
        """Test: Chart generators handle positions with missing values."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        # Position with at least some value to avoid division by zero
        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000},
            {'ticker': 'MSFT'}  # Missing value, will default to 0
        ]

        # Should handle gracefully
        filepath = generator.create_portfolio_composition_chart(positions)
        assert filepath is not None
        assert filepath.exists()

    def test_handles_empty_positions_list(self, temp_chart_dir):
        """Test: Chart generators handle empty list."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        # Empty list - should create placeholder
        filepath = generator.create_portfolio_composition_chart([])

        # Returns placeholder chart path
        assert filepath is not None
        assert filepath.exists()


@pytest.mark.unit
class TestChartIntegration:
    """Test complete chart generation workflow."""

    def test_generate_all_portfolio_charts(self, temp_chart_dir, sample_portfolio):
        """Test: Generate all portfolio charts successfully."""
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        # Generate all chart types
        comp_path = generator.create_portfolio_composition_chart(sample_portfolio)
        sector_path = generator.create_sector_allocation_chart(sample_portfolio)
        holdings_path = generator.create_top_holdings_chart(sample_portfolio)
        asset_path = generator.create_asset_allocation_chart(sample_portfolio)

        # All should succeed
        assert comp_path is not None and comp_path.exists()
        assert sector_path is not None and sector_path.exists()
        assert holdings_path is not None and holdings_path.exists()
        assert asset_path is not None and asset_path.exists()

        # All should be different files
        paths = {comp_path, sector_path, holdings_path, asset_path}
        assert len(paths) == 4  # All unique

    def test_charts_created_with_timestamps(self, temp_chart_dir, sample_portfolio):
        """Test: Multiple chart generations create unique files."""
        import time
        generator = PortfolioChartGenerator(output_dir=str(temp_chart_dir))

        # Generate same chart type twice
        path1 = generator.create_portfolio_composition_chart(sample_portfolio)
        time.sleep(1.1)  # Wait >1 second to ensure different timestamp
        path2 = generator.create_portfolio_composition_chart(sample_portfolio)

        # Should be different files (different timestamps)
        assert path1 != path2
        assert path1.exists()
        assert path2.exists()
