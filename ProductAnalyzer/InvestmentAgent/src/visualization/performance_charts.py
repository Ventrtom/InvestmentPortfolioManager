"""
Performance and returns charts.

Generates charts for:
- Portfolio value over time
- Returns comparison
- Risk-return scatter plot
- Drawdown chart
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path

from .charts import ChartGenerator
from .themes import apply_chart_style, get_chart_config, get_performance_color, COLOR_PALETTES


class PerformanceChartGenerator(ChartGenerator):
    """Generate performance-specific charts."""

    def create_portfolio_value_chart(
        self,
        value_history: List[Dict],
        title: str = "Portfolio Value Over Time"
    ) -> Optional[Path]:
        """
        Create line chart of portfolio value over time.

        Args:
            value_history: List of dicts with 'date' and 'value' keys
            title: Chart title

        Returns:
            Path to saved chart or None if no data
        """
        if not value_history or len(value_history) < 2:
            return self.create_empty_chart_placeholder("Insufficient historical data")

        # Extract data
        dates = [datetime.fromisoformat(h['date']) if isinstance(h['date'], str) else h['date']
                for h in value_history]
        values = [h['value'] for h in value_history]

        # Create figure
        fig, ax = self.create_figure('wide')

        # Get line config
        line_config = get_chart_config('line')

        # Plot line
        ax.plot(
            dates,
            values,
            color=COLOR_PALETTES['performance']['positive'],
            **line_config
        )

        # Fill area under curve
        ax.fill_between(
            dates,
            values,
            alpha=0.2,
            color=COLOR_PALETTES['performance']['positive']
        )

        # Apply styling
        apply_chart_style(ax, title=title, xlabel="Date", ylabel="Portfolio Value (USD)")

        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')

        # Format y-axis currency
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: self.format_currency(x)))

        # Add current value annotation
        current_value = values[-1]
        ax.annotate(
            f'Current: {self.format_currency(current_value)}',
            xy=(dates[-1], current_value),
            xytext=(10, 10),
            textcoords='offset points',
            fontsize=10,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8),
            arrowprops=dict(arrowstyle='->', color='black', lw=1.5)
        )

        plt.tight_layout()
        self.add_watermark(fig)
        filepath = self.save_chart(fig, "portfolio_value")
        self.close_figure(fig)

        return filepath

    def create_returns_comparison_chart(
        self,
        returns_data: Dict[str, float],
        title: str = "Returns Comparison"
    ) -> Optional[Path]:
        """
        Create bar chart comparing returns across different timeframes.

        Args:
            returns_data: Dict of timeframe -> return percentage (e.g., {'1M': 0.05, '3M': 0.12})
            title: Chart title

        Returns:
            Path to saved chart or None if no data
        """
        if not returns_data or len(returns_data) == 0:
            return self.create_empty_chart_placeholder("No returns data available")

        # Extract data
        timeframes = list(returns_data.keys())
        returns = list(returns_data.values())

        # Convert to percentages
        returns_pct = [r * 100 for r in returns]

        # Create figure
        fig, ax = self.create_figure('medium')

        # Color bars by performance
        colors = [get_performance_color(r) for r in returns]

        # Create bar chart
        bars = ax.bar(
            timeframes,
            returns_pct,
            color=colors,
            edgecolor='white',
            linewidth=0.5
        )

        # Apply styling
        apply_chart_style(ax, title=title, ylabel="Return (%)")

        # Add horizontal line at 0
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.8, alpha=0.5)

        # Add value annotations
        for bar, ret_pct in zip(bars, returns_pct):
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.,
                height,
                f'{ret_pct:+.2f}%',
                ha='center',
                va='bottom' if height > 0 else 'top',
                fontsize=9,
                color='#212529',
                fontweight='bold'
            )

        plt.tight_layout()
        self.add_watermark(fig)
        filepath = self.save_chart(fig, "returns_comparison")
        self.close_figure(fig)

        return filepath

    def create_risk_return_scatter(
        self,
        positions: List[Dict],
        title: str = "Risk-Return Analysis"
    ) -> Optional[Path]:
        """
        Create scatter plot of risk vs return for holdings.

        Args:
            positions: List of position dicts with return and volatility data
            title: Chart title

        Returns:
            Path to saved chart or None if no data
        """
        if not positions or len(positions) < 2:
            return self.create_empty_chart_placeholder("Insufficient position data")

        # Extract data (filter positions with valid data)
        valid_positions = [
            p for p in positions
            if p.get('volatility') is not None and p.get('unrealized_gain_percent') is not None
        ]

        if len(valid_positions) < 2:
            return self.create_empty_chart_placeholder("Insufficient risk/return data")

        tickers = [p['ticker'] for p in valid_positions]
        returns = [p['unrealized_gain_percent'] for p in valid_positions]
        volatilities = [p.get('volatility', 0) * 100 for p in valid_positions]  # Convert to percentage
        sizes = [p.get('current_value_base_currency', 1000) for p in valid_positions]

        # Normalize sizes for visualization
        max_size = max(sizes) if sizes else 1
        normalized_sizes = [(s / max_size) * 500 + 50 for s in sizes]

        # Create figure
        fig, ax = self.create_figure('square')

        # Get scatter config
        scatter_config = get_chart_config('scatter')

        # Color by return
        colors = [get_performance_color(r) for r in returns]

        # Create scatter plot
        scatter = ax.scatter(
            volatilities,
            returns,
            s=normalized_sizes,
            c=colors,
            alpha=scatter_config['alpha'],
            edgecolors=scatter_config['edgecolors'],
            linewidths=scatter_config['linewidths']
        )

        # Apply styling
        apply_chart_style(ax, title=title, xlabel="Risk (Volatility %)", ylabel="Return (%)")

        # Add quadrant lines
        ax.axhline(y=0, color='black', linestyle='--', linewidth=0.8, alpha=0.5)
        ax.axvline(x=np.median(volatilities), color='black', linestyle='--', linewidth=0.8, alpha=0.5)

        # Annotate points
        for ticker, vol, ret in zip(tickers, volatilities, returns):
            ax.annotate(
                ticker,
                (vol, ret),
                fontsize=8,
                ha='center',
                va='bottom',
                alpha=0.8
            )

        plt.tight_layout()
        self.add_watermark(fig)
        filepath = self.save_chart(fig, "risk_return_scatter")
        self.close_figure(fig)

        return filepath

    def create_drawdown_chart(
        self,
        value_history: List[Dict],
        title: str = "Portfolio Drawdown"
    ) -> Optional[Path]:
        """
        Create area chart showing drawdown over time.

        Args:
            value_history: List of dicts with 'date' and 'value' keys
            title: Chart title

        Returns:
            Path to saved chart or None if no data
        """
        if not value_history or len(value_history) < 2:
            return self.create_empty_chart_placeholder("Insufficient historical data")

        # Extract data
        dates = [datetime.fromisoformat(h['date']) if isinstance(h['date'], str) else h['date']
                for h in value_history]
        values = np.array([h['value'] for h in value_history])

        # Calculate running maximum
        running_max = np.maximum.accumulate(values)

        # Calculate drawdown
        drawdown = ((values - running_max) / running_max) * 100  # In percentage

        # Create figure
        fig, ax = self.create_figure('wide')

        # Plot drawdown
        ax.fill_between(
            dates,
            drawdown,
            0,
            alpha=0.5,
            color=COLOR_PALETTES['performance']['negative']
        )

        ax.plot(
            dates,
            drawdown,
            color=COLOR_PALETTES['performance']['negative'],
            linewidth=2
        )

        # Apply styling
        apply_chart_style(ax, title=title, xlabel="Date", ylabel="Drawdown (%)")

        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')

        # Add horizontal line at 0
        ax.axhline(y=0, color='black', linestyle='-', linewidth=1, alpha=0.5)

        # Find and annotate max drawdown
        max_dd_idx = np.argmin(drawdown)
        max_dd_value = drawdown[max_dd_idx]
        max_dd_date = dates[max_dd_idx]

        ax.annotate(
            f'Max Drawdown: {max_dd_value:.2f}%',
            xy=(max_dd_date, max_dd_value),
            xytext=(10, -20),
            textcoords='offset points',
            fontsize=10,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.9),
            arrowprops=dict(arrowstyle='->', color='red', lw=1.5)
        )

        plt.tight_layout()
        self.add_watermark(fig)
        filepath = self.save_chart(fig, "drawdown")
        self.close_figure(fig)

        return filepath
