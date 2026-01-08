"""
Portfolio composition and allocation charts.

Generates charts for:
- Portfolio composition (pie chart)
- Sector allocation
- Geographic allocation
- Asset type allocation
- Top holdings
"""

import matplotlib.pyplot as plt
import numpy as np
from typing import List, Dict, Optional
from pathlib import Path

from .charts import ChartGenerator
from .themes import apply_chart_style, get_chart_config, get_color_palette


class PortfolioChartGenerator(ChartGenerator):
    """Generate portfolio-specific charts."""

    def create_portfolio_composition_chart(
        self,
        positions: List[Dict],
        title: str = "Portfolio Composition"
    ) -> Optional[Path]:
        """
        Create pie chart of portfolio composition by ticker.

        Args:
            positions: List of position dictionaries with ticker and current_value_base_currency
            title: Chart title

        Returns:
            Path to saved chart or None if no data
        """
        if not positions or len(positions) == 0:
            return self.create_empty_chart_placeholder("No positions in portfolio")

        # Extract data
        tickers = [p['ticker'] for p in positions]
        values = [p.get('current_value_base_currency', 0) for p in positions]

        # Create figure
        fig, ax = self.create_figure('square')

        # Get pie chart config
        pie_config = get_chart_config('pie')
        colors = get_color_palette('default')

        # Create explode array for large slices
        total_value = sum(values)
        explode = [
            pie_config['explode_amount'] if (v / total_value) > pie_config['explode_threshold'] else 0
            for v in values
        ]

        # Create pie chart
        wedges, texts, autotexts = ax.pie(
            values,
            labels=tickers,
            autopct=pie_config['autopct'],
            startangle=pie_config['startangle'],
            colors=colors,
            explode=explode,
            pctdistance=pie_config['pctdistance'],
            textprops=pie_config['textprops']
        )

        # Make percentage text bold
        for autotext in autotexts:
            autotext.set_fontweight('bold')
            autotext.set_color('white')

        ax.set_title(
            title,
            fontsize=14,
            fontweight='bold',
            pad=20
        )

        # Add legend with values
        legend_labels = [
            f"{ticker}: {self.format_currency(value)}"
            for ticker, value in zip(tickers, values)
        ]
        ax.legend(
            legend_labels,
            loc='center left',
            bbox_to_anchor=(1, 0, 0.5, 1),
            fontsize=9
        )

        # Equal aspect ratio ensures circular pie
        ax.axis('equal')

        self.add_watermark(fig)
        filepath = self.save_chart(fig, "portfolio_composition")
        self.close_figure(fig)

        return filepath

    def create_sector_allocation_chart(
        self,
        positions: List[Dict],
        title: str = "Sector Allocation"
    ) -> Optional[Path]:
        """
        Create bar chart of sector allocation.

        Args:
            positions: List of position dictionaries with sector and current_value_base_currency
            title: Chart title

        Returns:
            Path to saved chart or None if no data
        """
        if not positions or len(positions) == 0:
            return self.create_empty_chart_placeholder("No sector data available")

        # Aggregate by sector
        sector_values = {}
        for position in positions:
            sector = position.get('sector', 'Unknown')
            value = position.get('current_value_base_currency', 0)
            sector_values[sector] = sector_values.get(sector, 0) + value

        if not sector_values:
            return self.create_empty_chart_placeholder("No sector data available")

        # Sort by value
        sectors = list(sector_values.keys())
        values = list(sector_values.values())
        sorted_indices = np.argsort(values)[::-1]  # Descending order

        sectors = [sectors[i] for i in sorted_indices]
        values = [values[i] for i in sorted_indices]

        # Calculate percentages
        total_value = sum(values)
        percentages = [(v / total_value) * 100 for v in values]

        # Create figure
        fig, ax = self.create_figure('medium')

        # Get colors
        colors = get_color_palette('sectors')

        # Create bar chart
        bars = ax.bar(
            sectors,
            values,
            color=[colors[i % len(colors)] for i in range(len(sectors))],
            edgecolor='white',
            linewidth=0.5
        )

        # Apply styling
        apply_chart_style(ax, title=title, ylabel="Value (USD)")

        # Rotate x-axis labels
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')

        # Add value annotations
        for bar, pct in zip(bars, percentages):
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.,
                height,
                f'{self.format_currency(height)}\n({pct:.1f}%)',
                ha='center',
                va='bottom',
                fontsize=8,
                color='#212529'
            )

        # Adjust layout
        plt.tight_layout()

        self.add_watermark(fig)
        filepath = self.save_chart(fig, "sector_allocation")
        self.close_figure(fig)

        return filepath

    def create_top_holdings_chart(
        self,
        positions: List[Dict],
        top_n: int = 10,
        title: str = "Top 10 Holdings"
    ) -> Optional[Path]:
        """
        Create horizontal bar chart of top holdings.

        Args:
            positions: List of position dictionaries
            top_n: Number of top positions to show
            title: Chart title

        Returns:
            Path to saved chart or None if no data
        """
        if not positions or len(positions) == 0:
            return self.create_empty_chart_placeholder("No holdings data available")

        # Sort by value and take top N
        sorted_positions = sorted(
            positions,
            key=lambda p: p.get('current_value_base_currency', 0),
            reverse=True
        )[:top_n]

        tickers = [p['ticker'] for p in sorted_positions]
        values = [p.get('current_value_base_currency', 0) for p in sorted_positions]
        pnl_pcts = [p.get('unrealized_gain_percent', 0) for p in sorted_positions]

        # Reverse for top-to-bottom display
        tickers = tickers[::-1]
        values = values[::-1]
        pnl_pcts = pnl_pcts[::-1]

        # Create figure
        fig, ax = self.create_figure('medium')

        # Color bars by P&L
        from .themes import get_performance_color
        colors = [get_performance_color(pnl) for pnl in pnl_pcts]

        # Create horizontal bar chart
        bars = ax.barh(
            tickers,
            values,
            color=colors,
            edgecolor='white',
            linewidth=0.5
        )

        # Apply styling
        apply_chart_style(ax, title=title, xlabel="Value (USD)")

        # Add value annotations
        for bar, value, pnl_pct in zip(bars, values, pnl_pcts):
            width = bar.get_width()
            ax.text(
                width,
                bar.get_y() + bar.get_height() / 2.,
                f'  {self.format_currency(value)} ({pnl_pct:+.1f}%)',
                ha='left',
                va='center',
                fontsize=8,
                color='#212529'
            )

        # Adjust layout
        plt.tight_layout()

        self.add_watermark(fig)
        filepath = self.save_chart(fig, "top_holdings")
        self.close_figure(fig)

        return filepath

    def create_asset_allocation_chart(
        self,
        positions: List[Dict],
        title: str = "Asset Type Allocation"
    ) -> Optional[Path]:
        """
        Create pie chart of asset type allocation (Stocks vs ETFs).

        Args:
            positions: List of position dictionaries with asset_type
            title: Chart title

        Returns:
            Path to saved chart or None if no data
        """
        if not positions or len(positions) == 0:
            return self.create_empty_chart_placeholder("No asset data available")

        # Aggregate by asset type
        asset_values = {}
        for position in positions:
            asset_type = position.get('asset_type', 'STOCK')
            value = position.get('current_value_base_currency', 0)
            asset_values[asset_type] = asset_values.get(asset_type, 0) + value

        if not asset_values:
            return self.create_empty_chart_placeholder("No asset data available")

        # Extract data
        asset_types = list(asset_values.keys())
        values = list(asset_values.values())

        # Create figure
        fig, ax = self.create_figure('square')

        # Get colors
        colors = get_color_palette('default')

        # Create pie chart
        pie_config = get_chart_config('pie')
        wedges, texts, autotexts = ax.pie(
            values,
            labels=asset_types,
            autopct=pie_config['autopct'],
            startangle=pie_config['startangle'],
            colors=colors,
            textprops=pie_config['textprops']
        )

        # Make percentage text bold
        for autotext in autotexts:
            autotext.set_fontweight('bold')
            autotext.set_color('white')

        ax.set_title(
            title,
            fontsize=14,
            fontweight='bold',
            pad=20
        )

        # Add legend with values
        total_value = sum(values)
        legend_labels = [
            f"{asset_type}: {self.format_currency(value)} ({(value/total_value)*100:.1f}%)"
            for asset_type, value in zip(asset_types, values)
        ]
        ax.legend(
            legend_labels,
            loc='center left',
            bbox_to_anchor=(1, 0, 0.5, 1),
            fontsize=9
        )

        ax.axis('equal')

        self.add_watermark(fig)
        filepath = self.save_chart(fig, "asset_allocation")
        self.close_figure(fig)

        return filepath
