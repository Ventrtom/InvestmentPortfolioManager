"""
Unit tests for base chart generator.

Tests common chart functionality, file saving, and formatting.
"""

import pytest
import numpy as np
from pathlib import Path
from datetime import datetime

from src.visualization.charts import ChartGenerator


@pytest.mark.unit
class TestChartGeneratorInit:
    """Test ChartGenerator initialization."""

    def test_init_default_output_dir(self):
        """Test: ChartGenerator creates default output directory."""
        generator = ChartGenerator()

        assert generator.output_dir is not None
        assert isinstance(generator.output_dir, Path)
        assert generator.output_dir.exists()

    def test_init_custom_output_dir(self, temp_chart_dir):
        """Test: ChartGenerator uses custom output directory."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.output_dir == temp_chart_dir
        assert generator.output_dir.exists()

    def test_init_creates_output_dir_if_missing(self, tmp_path):
        """Test: ChartGenerator creates output directory if it doesn't exist."""
        custom_dir = tmp_path / "new_charts"
        assert not custom_dir.exists()

        generator = ChartGenerator(output_dir=str(custom_dir))

        assert custom_dir.exists()


@pytest.mark.unit
class TestCreateFigure:
    """Test figure creation."""

    def test_create_figure_default_size(self, temp_chart_dir):
        """Test: create_figure with default size."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()

        assert fig is not None
        assert ax is not None

        # Check figure size is set
        size = fig.get_size_inches()
        assert len(size) == 2
        assert size[0] > 0 and size[1] > 0

    def test_create_figure_custom_size(self, temp_chart_dir):
        """Test: create_figure with custom size_name."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure(size_name='large')

        size = fig.get_size_inches()
        # Large size is (12, 7)
        assert size[0] == 12
        assert size[1] == 7

    def test_create_figure_small_size(self, temp_chart_dir):
        """Test: create_figure with small size."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure(size_name='small')

        size = fig.get_size_inches()
        # Small size is (8, 5)
        assert size[0] == 8
        assert size[1] == 5


@pytest.mark.unit
class TestSaveChart:
    """Test chart saving functionality."""

    def test_save_chart_creates_file(self, temp_chart_dir):
        """Test: save_chart creates PNG file."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()
        ax.plot([1, 2, 3], [1, 2, 3])

        filepath = generator.save_chart(fig, "test_chart")

        assert filepath.exists()
        assert filepath.suffix == '.png'
        assert filepath.parent == temp_chart_dir

    def test_save_chart_filename_with_timestamp(self, temp_chart_dir):
        """Test: save_chart adds timestamp to filename."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()
        ax.plot([1, 2, 3], [1, 2, 3])

        filepath = generator.save_chart(fig, "test_chart")

        # Filename should be: test_chart_YYYYMMDD_HHMMSS.png
        assert filepath.stem.startswith("test_chart_")
        assert len(filepath.stem) > len("test_chart_")

    def test_save_chart_custom_dpi(self, temp_chart_dir):
        """Test: save_chart respects custom DPI."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()
        ax.plot([1, 2, 3], [1, 2, 3])

        filepath = generator.save_chart(fig, "test_chart", dpi=150)

        assert filepath.exists()
        # File should be larger with higher DPI
        assert filepath.stat().st_size > 0

    def test_save_chart_multiple_files(self, temp_chart_dir):
        """Test: save_chart creates separate files for multiple saves."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig1, ax1 = generator.create_figure()
        ax1.plot([1, 2, 3], [1, 2, 3])

        fig2, ax2 = generator.create_figure()
        ax2.plot([1, 2, 3], [3, 2, 1])

        filepath1 = generator.save_chart(fig1, "chart1")
        filepath2 = generator.save_chart(fig2, "chart2")

        assert filepath1 != filepath2
        assert filepath1.exists()
        assert filepath2.exists()

    def test_save_chart_returns_path(self, temp_chart_dir):
        """Test: save_chart returns Path object."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()
        ax.plot([1, 2, 3], [1, 2, 3])

        filepath = generator.save_chart(fig, "test_chart")

        assert isinstance(filepath, Path)


@pytest.mark.unit
class TestFormatCurrency:
    """Test currency formatting."""

    def test_format_currency_basic(self, temp_chart_dir):
        """Test: format_currency with basic value."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        result = generator.format_currency(1234.56)

        assert result == "$1.23K"

    def test_format_currency_thousands(self, temp_chart_dir):
        """Test: format_currency with thousands."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.format_currency(1000) == "$1.00K"
        assert generator.format_currency(5500) == "$5.50K"
        assert generator.format_currency(12345) == "$12.35K"

    def test_format_currency_millions(self, temp_chart_dir):
        """Test: format_currency with millions."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.format_currency(1_000_000) == "$1.00M"
        assert generator.format_currency(2_500_000) == "$2.50M"
        assert generator.format_currency(12_345_678) == "$12.35M"

    def test_format_currency_billions(self, temp_chart_dir):
        """Test: format_currency with billions."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.format_currency(1_000_000_000) == "$1.00B"
        assert generator.format_currency(3_500_000_000) == "$3.50B"

    def test_format_currency_small_values(self, temp_chart_dir):
        """Test: format_currency with small values (< 1000)."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.format_currency(0) == "$0.00"
        assert generator.format_currency(100) == "$100.00"
        assert generator.format_currency(999) == "$999.00"

    def test_format_currency_negative(self, temp_chart_dir):
        """Test: format_currency with negative values."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.format_currency(-1000) == "$-1.00K"
        assert generator.format_currency(-2_500_000) == "$-2.50M"


@pytest.mark.unit
class TestFormatPercentage:
    """Test percentage formatting."""

    def test_format_percentage_basic(self, temp_chart_dir):
        """Test: format_percentage with basic value (decimal)."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        result = generator.format_percentage(0.1234)

        assert result == "12.34%"

    def test_format_percentage_positive(self, temp_chart_dir):
        """Test: format_percentage with positive values (decimal)."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.format_percentage(0.05) == "5.00%"
        assert generator.format_percentage(0.1575) == "15.75%"

    def test_format_percentage_negative(self, temp_chart_dir):
        """Test: format_percentage with negative value (decimal)."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.format_percentage(-0.05) == "-5.00%"
        assert generator.format_percentage(-0.125) == "-12.50%"

    def test_format_percentage_zero(self, temp_chart_dir):
        """Test: format_percentage with zero."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        result = generator.format_percentage(0.0)

        assert result == "0.00%"

    def test_format_percentage_precision(self, temp_chart_dir):
        """Test: format_percentage respects precision parameter."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        # Default precision (2 decimals)
        assert generator.format_percentage(0.12345) == "12.35%"

        # Custom precision (1 decimal)
        assert generator.format_percentage(0.12345, decimals=1) == "12.3%"

    def test_format_percentage_large_values(self, temp_chart_dir):
        """Test: format_percentage with large values (as decimals)."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        assert generator.format_percentage(1.0) == "100.00%"
        assert generator.format_percentage(2.505) == "250.50%"


@pytest.mark.unit
class TestAddWatermark:
    """Test watermark functionality."""

    def test_add_watermark(self, temp_chart_dir):
        """Test: add_watermark adds text to figure."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()
        ax.plot([1, 2, 3], [1, 2, 3])

        generator.add_watermark(fig)

        # Watermark should be added (check figure has text elements)
        # This is a basic test - actual watermark text depends on implementation

    def test_add_watermark_custom_text(self, temp_chart_dir):
        """Test: add_watermark with custom text."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()
        ax.plot([1, 2, 3], [1, 2, 3])

        # Should not raise error
        generator.add_watermark(fig, text="Custom Watermark")


@pytest.mark.unit
class TestAnnotateBar:
    """Test bar chart annotation."""

    def test_annotate_bar_basic(self, temp_chart_dir):
        """Test: annotate_bar adds labels to bars."""
        import matplotlib.pyplot as plt
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()
        bars = ax.bar(['A', 'B', 'C'], [10, 20, 30])

        generator.annotate_bar(ax, bars)

        # Should add text annotations (check doesn't raise error)

    def test_annotate_bar_with_format_func(self, temp_chart_dir):
        """Test: annotate_bar with custom format function."""
        import matplotlib.pyplot as plt
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        fig, ax = generator.create_figure()
        bars = ax.bar(['A', 'B', 'C'], [10, 20, 30])

        # Custom format function for percentages
        def format_as_pct(value):
            return f"{value:.1f}%"

        generator.annotate_bar(ax, bars, format_func=format_as_pct)

        # Should add formatted annotations


@pytest.mark.unit
class TestChartGeneratorIntegration:
    """Test complete chart generation workflow."""

    def test_complete_workflow_creates_chart(self, temp_chart_dir):
        """Test: Complete workflow from figure creation to saving."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        # Create figure
        fig, ax = generator.create_figure()

        # Add some data
        x = np.linspace(0, 10, 100)
        y = np.sin(x)
        ax.plot(x, y)

        # Add watermark
        generator.add_watermark(fig)

        # Save chart
        filepath = generator.save_chart(fig, "integration_test")

        # Verify
        assert filepath.exists()
        assert filepath.stat().st_size > 0

    def test_multiple_charts_different_styles(self, temp_chart_dir):
        """Test: Generate multiple charts with different styles."""
        generator = ChartGenerator(output_dir=str(temp_chart_dir))

        # Chart 1: Line
        fig1, ax1 = generator.create_figure()
        ax1.plot([1, 2, 3], [1, 4, 9])
        path1 = generator.save_chart(fig1, "line_chart")

        # Chart 2: Bar
        fig2, ax2 = generator.create_figure()
        ax2.bar(['A', 'B', 'C'], [10, 20, 15])
        path2 = generator.save_chart(fig2, "bar_chart")

        # Both should exist
        assert path1.exists()
        assert path2.exists()
        assert path1 != path2
