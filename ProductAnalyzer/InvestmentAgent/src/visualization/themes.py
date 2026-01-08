"""
Chart styling themes and configuration.

Provides consistent styling across all charts:
- Color palettes
- Font settings
- Layout configurations
"""

from typing import Dict, List

# Color palettes
COLOR_PALETTES = {
    'default': [
        '#2E86AB',  # Blue
        '#A23B72',  # Purple
        '#F18F01',  # Orange
        '#C73E1D',  # Red
        '#6A994E',  # Green
        '#BC4B51',  # Dark Red
        '#8B5A3C',  # Brown
        '#5E60CE',  # Indigo
        '#F4A261',  # Light Orange
        '#2A9D8F',  # Teal
    ],
    'performance': {
        'positive': '#6A994E',  # Green
        'negative': '#C73E1D',  # Red
        'neutral': '#808080',   # Gray
        'benchmark': '#2E86AB', # Blue
    },
    'sectors': [
        '#2E86AB',  # Technology
        '#A23B72',  # Financials
        '#F18F01',  # Healthcare
        '#C73E1D',  # Consumer
        '#6A994E',  # Industrial
        '#BC4B51',  # Energy
        '#8B5A3C',  # Materials
        '#5E60CE',  # Utilities
        '#F4A261',  # Real Estate
        '#2A9D8F',  # Communication
    ],
}

# Chart style configuration
CHART_STYLE = {
    'figure': {
        'facecolor': 'white',
        'edgecolor': 'none',
        'dpi': 100,
    },
    'axes': {
        'facecolor': '#F8F9FA',
        'edgecolor': '#DEE2E6',
        'linewidth': 1.0,
        'grid': True,
        'grid_alpha': 0.3,
        'grid_linestyle': '--',
        'grid_linewidth': 0.8,
    },
    'title': {
        'fontsize': 14,
        'fontweight': 'bold',
        'color': '#212529',
        'pad': 15,
    },
    'labels': {
        'fontsize': 10,
        'color': '#495057',
    },
    'legend': {
        'fontsize': 9,
        'frameon': True,
        'fancybox': True,
        'shadow': True,
        'framealpha': 0.9,
        'loc': 'best',
    },
    'ticks': {
        'labelsize': 9,
        'color': '#6C757D',
    },
}

# Figure sizes (width, height in inches)
FIGURE_SIZES = {
    'small': (8, 5),
    'medium': (10, 6),
    'large': (12, 7),
    'wide': (14, 6),
    'square': (8, 8),
}

# Chart-specific configurations
CHART_CONFIGS = {
    'pie': {
        'explode_threshold': 0.15,  # Explode slices > 15%
        'explode_amount': 0.05,
        'startangle': 90,
        'autopct': '%1.1f%%',
        'pctdistance': 0.85,
        'textprops': {'fontsize': 9, 'color': '#212529'},
    },
    'bar': {
        'width': 0.7,
        'edgecolor': 'white',
        'linewidth': 0.5,
    },
    'line': {
        'linewidth': 2.0,
        'marker': 'o',
        'markersize': 4,
        'alpha': 0.8,
    },
    'scatter': {
        'alpha': 0.6,
        's': 100,  # marker size
        'edgecolors': 'white',
        'linewidths': 1,
    },
}


def get_color_palette(palette_name: str = 'default') -> List[str]:
    """
    Get color palette by name.

    Args:
        palette_name: Name of the palette

    Returns:
        List of color hex codes
    """
    if palette_name in COLOR_PALETTES:
        palette = COLOR_PALETTES[palette_name]
        # Handle dict-style palettes
        if isinstance(palette, dict):
            return list(palette.values())
        return palette
    return COLOR_PALETTES['default']


def get_performance_color(value: float) -> str:
    """
    Get color for performance value.

    Args:
        value: Performance value (positive or negative)

    Returns:
        Color hex code
    """
    if value > 0:
        return COLOR_PALETTES['performance']['positive']
    elif value < 0:
        return COLOR_PALETTES['performance']['negative']
    else:
        return COLOR_PALETTES['performance']['neutral']


def apply_chart_style(ax, title: str = None, xlabel: str = None, ylabel: str = None):
    """
    Apply consistent styling to matplotlib axes.

    Args:
        ax: Matplotlib axes object
        title: Chart title
        xlabel: X-axis label
        ylabel: Y-axis label
    """
    # Set facecolor
    ax.set_facecolor(CHART_STYLE['axes']['facecolor'])

    # Set spine colors
    for spine in ax.spines.values():
        spine.set_edgecolor(CHART_STYLE['axes']['edgecolor'])
        spine.set_linewidth(CHART_STYLE['axes']['linewidth'])

    # Set grid
    if CHART_STYLE['axes']['grid']:
        ax.grid(
            True,
            alpha=CHART_STYLE['axes']['grid_alpha'],
            linestyle=CHART_STYLE['axes']['grid_linestyle'],
            linewidth=CHART_STYLE['axes']['grid_linewidth'],
            color=CHART_STYLE['axes']['edgecolor']
        )

    # Set title
    if title:
        ax.set_title(
            title,
            fontsize=CHART_STYLE['title']['fontsize'],
            fontweight=CHART_STYLE['title']['fontweight'],
            color=CHART_STYLE['title']['color'],
            pad=CHART_STYLE['title']['pad']
        )

    # Set labels
    if xlabel:
        ax.set_xlabel(
            xlabel,
            fontsize=CHART_STYLE['labels']['fontsize'],
            color=CHART_STYLE['labels']['color']
        )

    if ylabel:
        ax.set_ylabel(
            ylabel,
            fontsize=CHART_STYLE['labels']['fontsize'],
            color=CHART_STYLE['labels']['color']
        )

    # Set tick parameters
    ax.tick_params(
        labelsize=CHART_STYLE['ticks']['labelsize'],
        colors=CHART_STYLE['ticks']['color']
    )


def get_figure_size(size_name: str = 'medium') -> tuple:
    """
    Get figure size by name.

    Args:
        size_name: Size name (small, medium, large, wide, square)

    Returns:
        Tuple of (width, height) in inches
    """
    return FIGURE_SIZES.get(size_name, FIGURE_SIZES['medium'])


def get_chart_config(chart_type: str) -> Dict:
    """
    Get configuration for specific chart type.

    Args:
        chart_type: Type of chart (pie, bar, line, scatter)

    Returns:
        Configuration dictionary
    """
    return CHART_CONFIGS.get(chart_type, {})
