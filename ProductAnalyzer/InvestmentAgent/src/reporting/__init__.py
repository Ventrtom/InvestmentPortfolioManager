"""
Reporting module.

Provides report generation functionality:
- ReportBuilder: Main report orchestrator
- Formatters: Markdown formatting utilities
"""

from .report_builder import ReportBuilder
from .formatters import (
    format_markdown_header,
    format_markdown_table,
    format_markdown_list,
    format_portfolio_summary_section,
    format_positions_section,
    format_performance_metrics_section,
    format_recommendations_section
)

__all__ = [
    'ReportBuilder',
    'format_markdown_header',
    'format_markdown_table',
    'format_markdown_list',
    'format_portfolio_summary_section',
    'format_positions_section',
    'format_performance_metrics_section',
    'format_recommendations_section',
]
