"""
Markdown report formatting utilities.

Provides functions to format data as markdown:
- Tables
- Lists
- Headers
- Sections
"""

from typing import List, Dict, Any
from datetime import datetime
from ..utils.formatters import (
    format_currency,
    format_percentage,
    format_datetime,
    format_number
)


def format_markdown_header(text: str, level: int = 1) -> str:
    """
    Format markdown header.

    Args:
        text: Header text
        level: Header level (1-6)

    Returns:
        Markdown header string
    """
    return f"{'#' * level} {text}\n\n"


def format_markdown_table(headers: List[str], rows: List[List[Any]]) -> str:
    """
    Format data as markdown table.

    Args:
        headers: List of column headers
        rows: List of rows (each row is a list of values)

    Returns:
        Markdown table string
    """
    if not headers or not rows:
        return ""

    # Create header row
    header_row = "| " + " | ".join(str(h) for h in headers) + " |"

    # Create separator row
    separator = "| " + " | ".join("---" for _ in headers) + " |"

    # Create data rows
    data_rows = []
    for row in rows:
        row_str = "| " + " | ".join(str(v) for v in row) + " |"
        data_rows.append(row_str)

    # Combine all
    table = "\n".join([header_row, separator] + data_rows) + "\n\n"

    return table


def format_markdown_list(items: List[str], ordered: bool = False) -> str:
    """
    Format list as markdown.

    Args:
        items: List items
        ordered: Use ordered (numbered) list

    Returns:
        Markdown list string
    """
    if not items:
        return ""

    if ordered:
        formatted = "\n".join(f"{i+1}. {item}" for i, item in enumerate(items))
    else:
        formatted = "\n".join(f"- {item}" for item in items)

    return formatted + "\n\n"


def format_portfolio_summary_section(summary: Dict) -> str:
    """
    Format portfolio summary as markdown section.

    Args:
        summary: Portfolio summary dictionary

    Returns:
        Markdown formatted section
    """
    section = format_markdown_header("Portfolio Summary", 2)

    # Key metrics table
    metrics = [
        ["Portfolio Value", format_currency(summary.get('total_value', 0), summary.get('base_currency', 'USD'))],
        ["Total Cost", format_currency(summary.get('total_cost', 0), summary.get('base_currency', 'USD'))],
        ["Unrealized Gain/Loss", format_currency(summary.get('total_unrealized_gain', 0), summary.get('base_currency', 'USD'))],
        ["Return", format_percentage(summary.get('total_unrealized_gain_percent', 0) / 100, include_sign=True)],
        ["Number of Positions", str(summary.get('total_positions', 0))],
    ]

    section += format_markdown_table(["Metric", "Value"], metrics)

    return section


def format_positions_section(positions: List[Dict]) -> str:
    """
    Format positions as markdown section.

    Args:
        positions: List of position dictionaries

    Returns:
        Markdown formatted section
    """
    if not positions:
        return format_markdown_header("Current Positions", 2) + "*No positions in portfolio*\n\n"

    section = format_markdown_header("Current Positions", 2)

    # Sort by value (descending)
    sorted_positions = sorted(
        positions,
        key=lambda p: p.get('current_value_base_currency', 0),
        reverse=True
    )

    # Create table rows
    rows = []
    for pos in sorted_positions[:10]:  # Top 10
        rows.append([
            pos['ticker'],
            format_number(pos.get('quantity', 0)),
            format_currency(pos.get('avg_cost_basis', 0)),
            format_currency(pos.get('current_value_base_currency', 0)),
            format_percentage(pos.get('unrealized_gain_percent', 0) / 100, include_sign=True)
        ])

    headers = ["Ticker", "Quantity", "Avg Cost", "Current Value", "Return %"]
    section += format_markdown_table(headers, rows)

    if len(positions) > 10:
        section += f"*...and {len(positions) - 10} more positions*\n\n"

    return section


def format_performance_metrics_section(metrics: Dict) -> str:
    """
    Format performance metrics as markdown section.

    Args:
        metrics: Performance metrics dictionary

    Returns:
        Markdown formatted section
    """
    section = format_markdown_header("Performance Metrics", 2)

    # Returns subsection
    section += format_markdown_header("Returns", 3)

    returns_rows = []
    for period, value in [
        ("All-Time", metrics.get('total_return_percent', 0)),
        ("CAGR", metrics.get('cagr', 0)),
    ]:
        if value is not None:
            returns_rows.append([period, format_percentage(value / 100 if abs(value) < 10 else value, include_sign=True)])

    if returns_rows:
        section += format_markdown_table(["Period", "Return"], returns_rows)

    # Risk metrics subsection
    section += format_markdown_header("Risk Metrics", 3)

    risk_rows = []
    for metric, value in [
        ("Volatility (Annualized)", metrics.get('volatility', 0)),
        ("Sharpe Ratio", metrics.get('sharpe_ratio', 0)),
        ("Max Drawdown", metrics.get('max_drawdown_percent', 0)),
    ]:
        if value is not None:
            if "Sharpe" in metric:
                risk_rows.append([metric, format_number(value, decimals=2)])
            else:
                risk_rows.append([metric, format_percentage(value / 100 if abs(value) < 10 else value)])

    if risk_rows:
        section += format_markdown_table(["Metric", "Value"], risk_rows)

    return section


def format_recommendations_section(recommendations: List[Dict]) -> str:
    """
    Format recommendations as markdown section.

    Args:
        recommendations: List of recommendation dictionaries

    Returns:
        Markdown formatted section
    """
    if not recommendations:
        return format_markdown_header("Recommendations", 2) + "*No recommendations available*\n\n"

    section = format_markdown_header("Recommendations", 2)

    # Group by action
    buy_recs = [r for r in recommendations if r.get('action') == 'BUY']
    sell_recs = [r for r in recommendations if r.get('action') == 'SELL']
    hold_recs = [r for r in recommendations if r.get('action') == 'HOLD']

    # SELL recommendations
    if sell_recs:
        section += format_markdown_header("Consider Selling", 3)
        for rec in sell_recs:
            section += f"**{rec['ticker']}**: {rec.get('reasoning', 'No reasoning provided')}\n\n"

    # HOLD recommendations
    if hold_recs:
        section += format_markdown_header("Hold Current Position", 3)
        for rec in hold_recs[:5]:  # Top 5
            section += f"**{rec['ticker']}**: {rec.get('reasoning', 'No reasoning provided')}\n\n"

    # BUY recommendations
    if buy_recs:
        section += format_markdown_header("Consider Buying", 3)
        for rec in buy_recs:
            section += f"**{rec['ticker']}**: {rec.get('reasoning', 'No reasoning provided')}\n\n"

    return section


def format_chart_reference(chart_path: str, alt_text: str = "Chart") -> str:
    """
    Format chart image reference for markdown.

    Args:
        chart_path: Path to chart image
        alt_text: Alt text for image

    Returns:
        Markdown image reference
    """
    return f"![{alt_text}]({chart_path})\n\n"


def format_report_header(title: str, generated_at: datetime = None) -> str:
    """
    Format report header with title and metadata.

    Args:
        title: Report title
        generated_at: Generation timestamp

    Returns:
        Markdown formatted header
    """
    header = format_markdown_header(title, 1)

    if generated_at:
        header += f"*Generated: {format_datetime(generated_at)}*\n\n"

    header += "---\n\n"

    return header


def format_report_footer() -> str:
    """
    Format report footer.

    Returns:
        Markdown formatted footer
    """
    footer = "\n---\n\n"
    footer += "*This report was generated by Investment Portfolio Agent*\n\n"
    footer += f"*Report generated on {format_datetime(datetime.now())}*\n"

    return footer
