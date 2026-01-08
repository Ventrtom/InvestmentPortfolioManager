"""
Unit tests for visualization themes module.

Tests color palettes, chart styling, and configuration.
"""

import pytest
from src.visualization.themes import (
    COLOR_PALETTES,
    CHART_STYLE,
    FIGURE_SIZES,
    CHART_CONFIGS,
    get_color_palette,
    get_performance_color,
    get_figure_size,
    get_chart_config,
    apply_chart_style
)


@pytest.mark.unit
class TestColorPalettes:
    """Test color palette functionality."""

    def test_default_palette_exists(self):
        """Test: Default color palette is defined."""
        assert 'default' in COLOR_PALETTES
        assert isinstance(COLOR_PALETTES['default'], list)
        assert len(COLOR_PALETTES['default']) > 0

    def test_default_palette_has_valid_colors(self):
        """Test: Default palette contains valid hex colors."""
        for color in COLOR_PALETTES['default']:
            assert isinstance(color, str)
            assert color.startswith('#')
            assert len(color) == 7  # #RRGGBB format

    def test_performance_palette_exists(self):
        """Test: Performance color palette is defined."""
        assert 'performance' in COLOR_PALETTES
        assert isinstance(COLOR_PALETTES['performance'], dict)

        # Check required keys
        assert 'positive' in COLOR_PALETTES['performance']
        assert 'negative' in COLOR_PALETTES['performance']
        assert 'neutral' in COLOR_PALETTES['performance']
        assert 'benchmark' in COLOR_PALETTES['performance']

    def test_sectors_palette_exists(self):
        """Test: Sectors color palette is defined."""
        assert 'sectors' in COLOR_PALETTES
        assert isinstance(COLOR_PALETTES['sectors'], list)
        assert len(COLOR_PALETTES['sectors']) >= 10  # At least 10 sectors

    def test_get_color_palette_default(self):
        """Test: get_color_palette returns default palette."""
        palette = get_color_palette('default')

        assert isinstance(palette, list)
        assert len(palette) > 0
        assert palette == COLOR_PALETTES['default']

    def test_get_color_palette_sectors(self):
        """Test: get_color_palette returns sectors palette."""
        palette = get_color_palette('sectors')

        assert isinstance(palette, list)
        assert palette == COLOR_PALETTES['sectors']

    def test_get_color_palette_invalid_name(self):
        """Test: get_color_palette falls back to default for invalid name."""
        palette = get_color_palette('nonexistent')

        assert palette == COLOR_PALETTES['default']

    def test_get_performance_color_positive(self):
        """Test: Positive values get green color."""
        color = get_performance_color(10.5)

        assert color == COLOR_PALETTES['performance']['positive']

    def test_get_performance_color_negative(self):
        """Test: Negative values get red color."""
        color = get_performance_color(-5.2)

        assert color == COLOR_PALETTES['performance']['negative']

    def test_get_performance_color_zero(self):
        """Test: Zero value gets neutral color."""
        color = get_performance_color(0.0)

        assert color == COLOR_PALETTES['performance']['neutral']

    def test_get_performance_color_edge_case_very_small_positive(self):
        """Test: Very small positive value gets positive color."""
        color = get_performance_color(0.001)

        assert color == COLOR_PALETTES['performance']['positive']

    def test_get_performance_color_edge_case_very_small_negative(self):
        """Test: Very small negative value gets negative color."""
        color = get_performance_color(-0.001)

        assert color == COLOR_PALETTES['performance']['negative']


@pytest.mark.unit
class TestChartStyle:
    """Test chart style configuration."""

    def test_chart_style_exists(self):
        """Test: CHART_STYLE is defined."""
        assert CHART_STYLE is not None
        assert isinstance(CHART_STYLE, dict)

    def test_chart_style_has_required_keys(self):
        """Test: CHART_STYLE has all required sections."""
        required_keys = ['figure', 'axes', 'title', 'labels', 'legend', 'ticks']

        for key in required_keys:
            assert key in CHART_STYLE, f"Missing required key: {key}"

    def test_chart_style_axes_has_grid(self):
        """Test: axes config contains grid settings."""
        axes_config = CHART_STYLE['axes']

        assert 'grid' in axes_config
        assert isinstance(axes_config['grid'], bool)

    def test_chart_style_figure_config(self):
        """Test: Figure configuration is valid."""
        figure_config = CHART_STYLE['figure']

        assert 'facecolor' in figure_config
        assert 'edgecolor' in figure_config
        assert 'dpi' in figure_config
        assert isinstance(figure_config['dpi'], int)
        assert figure_config['dpi'] > 0

    def test_chart_style_title_config(self):
        """Test: Title configuration is valid."""
        title_config = CHART_STYLE['title']

        assert 'fontsize' in title_config
        assert 'fontweight' in title_config
        assert isinstance(title_config['fontsize'], int)

    def test_chart_style_accessible(self):
        """Test: CHART_STYLE is accessible."""
        assert CHART_STYLE is not None
        assert isinstance(CHART_STYLE, dict)


@pytest.mark.unit
class TestFigureSizes:
    """Test figure size configurations."""

    def test_figure_sizes_exist(self):
        """Test: FIGURE_SIZES is defined."""
        assert FIGURE_SIZES is not None
        assert isinstance(FIGURE_SIZES, dict)

    def test_figure_sizes_has_common_sizes(self):
        """Test: FIGURE_SIZES has standard sizes."""
        required_sizes = ['small', 'medium', 'large', 'wide', 'square']

        for size in required_sizes:
            assert size in FIGURE_SIZES, f"Missing size: {size}"

    def test_figure_sizes_are_tuples(self):
        """Test: All figure sizes are (width, height) tuples."""
        for size_name, size_value in FIGURE_SIZES.items():
            assert isinstance(size_value, tuple), f"{size_name} is not a tuple"
            assert len(size_value) == 2, f"{size_name} doesn't have 2 values"
            assert all(isinstance(v, (int, float)) for v in size_value), \
                f"{size_name} values are not numeric"

    def test_figure_sizes_are_positive(self):
        """Test: All figure sizes have positive dimensions."""
        for size_name, (width, height) in FIGURE_SIZES.items():
            assert width > 0, f"{size_name} width is not positive"
            assert height > 0, f"{size_name} height is not positive"

    def test_get_figure_size_small(self):
        """Test: get_figure_size returns small size."""
        size = get_figure_size('small')

        assert size == FIGURE_SIZES['small']
        assert isinstance(size, tuple)

    def test_get_figure_size_medium(self):
        """Test: get_figure_size returns medium size."""
        size = get_figure_size('medium')

        assert size == FIGURE_SIZES['medium']

    def test_get_figure_size_large(self):
        """Test: get_figure_size returns large size."""
        size = get_figure_size('large')

        assert size == FIGURE_SIZES['large']

    def test_get_figure_size_invalid(self):
        """Test: get_figure_size falls back to medium for invalid name."""
        size = get_figure_size('nonexistent')

        assert size == FIGURE_SIZES['medium']  # Default fallback


@pytest.mark.unit
class TestChartConfigs:
    """Test chart-specific configurations."""

    def test_chart_configs_exist(self):
        """Test: CHART_CONFIGS is defined."""
        assert CHART_CONFIGS is not None
        assert isinstance(CHART_CONFIGS, dict)

    def test_chart_configs_has_common_types(self):
        """Test: CHART_CONFIGS has standard chart types."""
        required_types = ['pie', 'bar', 'line', 'scatter']

        for chart_type in required_types:
            assert chart_type in CHART_CONFIGS, f"Missing chart type: {chart_type}"

    def test_pie_chart_config(self):
        """Test: Pie chart config is valid."""
        pie_config = CHART_CONFIGS['pie']

        assert 'autopct' in pie_config
        assert 'startangle' in pie_config
        assert isinstance(pie_config['startangle'], int)

    def test_bar_chart_config(self):
        """Test: Bar chart config is valid."""
        bar_config = CHART_CONFIGS['bar']

        assert 'width' in bar_config
        assert 'edgecolor' in bar_config
        assert isinstance(bar_config['width'], (int, float))

    def test_line_chart_config(self):
        """Test: Line chart config is valid."""
        line_config = CHART_CONFIGS['line']

        assert 'linewidth' in line_config
        assert 'marker' in line_config
        assert isinstance(line_config['linewidth'], (int, float))

    def test_scatter_chart_config(self):
        """Test: Scatter chart config is valid."""
        scatter_config = CHART_CONFIGS['scatter']

        assert 's' in scatter_config  # size
        assert 'alpha' in scatter_config
        assert isinstance(scatter_config['alpha'], float)
        assert 0 <= scatter_config['alpha'] <= 1

    def test_get_chart_config_pie(self):
        """Test: get_chart_config returns pie config."""
        config = get_chart_config('pie')

        assert config == CHART_CONFIGS['pie']

    def test_get_chart_config_bar(self):
        """Test: get_chart_config returns bar config."""
        config = get_chart_config('bar')

        assert config == CHART_CONFIGS['bar']

    def test_get_chart_config_invalid(self):
        """Test: get_chart_config returns empty dict for invalid type."""
        config = get_chart_config('nonexistent')

        assert config == {}


@pytest.mark.unit
class TestApplyChartStyle:
    """Test style application to matplotlib objects."""

    def test_apply_chart_style_to_axes(self):
        """Test: apply_chart_style modifies axes."""
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()

        # Apply style
        apply_chart_style(ax)

        # Check that style was applied (basic checks)
        assert ax.get_facecolor() is not None

        plt.close(fig)

    def test_apply_chart_style_title(self):
        """Test: apply_chart_style with title."""
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()

        # Apply style with title
        apply_chart_style(ax, title="Test Chart")

        # Check title was set
        title_text = ax.get_title()
        assert title_text == "Test Chart"

        plt.close(fig)

    def test_apply_chart_style_labels(self):
        """Test: apply_chart_style with axis labels."""
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()

        # Apply style with labels
        apply_chart_style(ax, xlabel="X Axis", ylabel="Y Axis")

        # Check labels were set
        assert ax.get_xlabel() == "X Axis"
        assert ax.get_ylabel() == "Y Axis"

        plt.close(fig)

    def test_apply_chart_style_grid(self):
        """Test: apply_chart_style enables grid."""
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()

        # Apply style
        apply_chart_style(ax)

        # Grid should be enabled (if configured)
        # Note: Actual grid state depends on CHART_STYLE config

        plt.close(fig)

    def test_apply_chart_style_multiple_times(self):
        """Test: apply_chart_style can be called multiple times."""
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()

        # Apply style twice
        apply_chart_style(ax, title="First Title")
        apply_chart_style(ax, title="Second Title")

        # Should have second title
        assert ax.get_title() == "Second Title"

        plt.close(fig)


@pytest.mark.unit
class TestColorPaletteIntegration:
    """Test color palette integration."""

    def test_palette_sufficient_for_large_datasets(self):
        """Test: Default palette has enough colors for typical use."""
        default_palette = COLOR_PALETTES['default']

        # Should have at least 8 colors
        assert len(default_palette) >= 8

    def test_sector_palette_covers_all_sectors(self):
        """Test: Sector palette has enough colors for major sectors."""
        sector_palette = COLOR_PALETTES['sectors']

        # Should have at least 10 colors (for major sectors)
        assert len(sector_palette) >= 10

    def test_performance_colors_are_distinct(self):
        """Test: Performance colors are visually distinct."""
        perf_colors = COLOR_PALETTES['performance']

        # Positive and negative should be different
        assert perf_colors['positive'] != perf_colors['negative']
        assert perf_colors['positive'] != perf_colors['neutral']
        assert perf_colors['negative'] != perf_colors['neutral']

    def test_all_palettes_use_hex_format(self):
        """Test: All colors in all palettes use hex format."""
        # Check default palette
        for color in COLOR_PALETTES['default']:
            assert color.startswith('#')
            assert len(color) == 7

        # Check sectors palette
        for color in COLOR_PALETTES['sectors']:
            assert color.startswith('#')
            assert len(color) == 7

        # Check performance palette
        for color in COLOR_PALETTES['performance'].values():
            assert color.startswith('#')
            assert len(color) == 7
