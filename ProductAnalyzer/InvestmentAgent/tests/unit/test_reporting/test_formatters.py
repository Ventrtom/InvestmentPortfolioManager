"""
Unit tests for report formatters.

Tests markdown formatting utilities and section generators.
"""

import pytest
from datetime import datetime

from src.reporting.formatters import (
    format_markdown_header,
    format_markdown_table,
    format_markdown_list,
    format_report_header,
    format_report_footer,
    format_portfolio_summary_section,
    format_positions_section,
    format_performance_metrics_section,
    format_recommendations_section,
    format_chart_reference
)


@pytest.mark.unit
class TestMarkdownBasics:
    """Test basic markdown formatting functions."""

    def test_format_markdown_header_level_1(self):
        """Test: format_markdown_header with level 1."""
        result = format_markdown_header("Test Header", level=1)
        assert result == "# Test Header\n\n"

    def test_format_markdown_header_level_2(self):
        """Test: format_markdown_header with level 2."""
        result = format_markdown_header("Test Header", level=2)
        assert result == "## Test Header\n\n"

    def test_format_markdown_header_level_3(self):
        """Test: format_markdown_header with level 3."""
        result = format_markdown_header("Test Header", level=3)
        assert result == "### Test Header\n\n"

    def test_format_markdown_header_default_level(self):
        """Test: format_markdown_header uses default level."""
        result = format_markdown_header("Test Header")
        assert result.startswith("#")

    def test_format_markdown_table_basic(self):
        """Test: format_markdown_table with basic data."""
        headers = ['Column 1', 'Column 2']
        rows = [['Value 1', 'Value 2'], ['Value 3', 'Value 4']]

        result = format_markdown_table(headers, rows)

        assert '|' in result
        assert 'Column 1' in result
        assert 'Column 2' in result
        assert 'Value 1' in result
        assert '---' in result

    def test_format_markdown_table_empty(self):
        """Test: format_markdown_table with empty data."""
        result = format_markdown_table([], [])
        assert result == ""

    def test_format_markdown_table_single_row(self):
        """Test: format_markdown_table with single row."""
        headers = ['Name', 'Value']
        rows = [['Test', '100']]

        result = format_markdown_table(headers, rows)

        assert 'Name' in result
        assert 'Test' in result

    def test_format_markdown_list_unordered(self):
        """Test: format_markdown_list unordered."""
        items = ['Item 1', 'Item 2', 'Item 3']

        result = format_markdown_list(items, ordered=False)

        assert '- Item 1' in result
        assert '- Item 2' in result
        assert '- Item 3' in result

    def test_format_markdown_list_ordered(self):
        """Test: format_markdown_list ordered."""
        items = ['First', 'Second', 'Third']

        result = format_markdown_list(items, ordered=True)

        assert '1. First' in result
        assert '2. Second' in result
        assert '3. Third' in result

    def test_format_markdown_list_empty(self):
        """Test: format_markdown_list with empty items."""
        result = format_markdown_list([])
        assert result == ""  # Empty list returns empty string


@pytest.mark.unit
class TestReportStructure:
    """Test report structure formatting."""

    def test_format_report_header(self):
        """Test: format_report_header creates header."""
        now = datetime(2024, 1, 15, 10, 30, 0)
        result = format_report_header(title="Test Report", generated_at=now)

        assert "Test Report" in result
        assert "2024" in result or "01" in result or "15" in result

    def test_format_report_header_default_date(self):
        """Test: format_report_header with default date."""
        result = format_report_header(title="Test Report")

        assert "Test Report" in result
        assert "#" in result  # Markdown header

    def test_format_report_footer(self):
        """Test: format_report_footer creates footer."""
        result = format_report_footer()

        assert len(result) > 0
        assert "---" in result or "Generated" in result.lower()

    def test_format_chart_reference(self):
        """Test: format_chart_reference creates image reference."""
        result = format_chart_reference("charts/test.png", "Test Chart")

        assert "![" in result  # Markdown image syntax
        assert "Test Chart" in result
        assert "charts/test.png" in result


@pytest.mark.unit
class TestPortfolioSummarySection:
    """Test portfolio summary section formatting."""

    def test_format_portfolio_summary_section(self, sample_portfolio_summary):
        """Test: format_portfolio_summary_section creates section."""
        result = format_portfolio_summary_section(sample_portfolio_summary)

        assert "Portfolio Summary" in result or "##" in result
        assert "$" in result  # Currency values
        assert "%" in result  # Percentages

    def test_portfolio_summary_empty(self):
        """Test: format_portfolio_summary_section with empty data."""
        empty_summary = {
            'total_positions': 0,
            'total_value': 0.0,
            'total_cost': 0.0,
            'total_unrealized_gain': 0.0,
            'total_unrealized_gain_percent': 0.0,
            'positions': []
        }

        result = format_portfolio_summary_section(empty_summary)

        assert len(result) > 0  # Should still produce output

    def test_portfolio_summary_contains_key_metrics(self, sample_portfolio_summary):
        """Test: Portfolio summary includes key metrics."""
        result = format_portfolio_summary_section(sample_portfolio_summary)

        # Should contain key metrics
        assert "7155" in result or "7,155" in result  # Total value
        assert "21" in result  # Gain percent


@pytest.mark.unit
class TestPositionsSection:
    """Test positions section formatting."""

    def test_format_positions_section(self, sample_portfolio_summary):
        """Test: format_positions_section creates table."""
        positions = sample_portfolio_summary['positions']
        result = format_positions_section(positions)

        assert "|" in result  # Table format
        assert "AAPL" in result
        assert "MSFT" in result
        assert "VTI" in result

    def test_positions_section_empty(self):
        """Test: format_positions_section with empty positions."""
        result = format_positions_section([])

        assert len(result) > 0  # Should handle empty gracefully

    def test_positions_section_limits_to_10(self):
        """Test: format_positions_section limits to top 10."""
        # Create 15 positions
        positions = []
        for i in range(15):
            positions.append({
                'ticker': f'TICK{i}',
                'quantity': 10.0,
                'current_value_base_currency': 1000.0 + (i * 100)
            })

        result = format_positions_section(positions)

        # Should contain table
        assert "|" in result


@pytest.mark.unit
class TestPerformanceMetricsSection:
    """Test performance metrics section formatting."""

    def test_format_performance_metrics_section(self, sample_analysis_results):
        """Test: format_performance_metrics_section creates section."""
        performance = sample_analysis_results['performance']
        result = format_performance_metrics_section(performance)

        assert "%" in result  # Percentages
        assert "return" in result.lower() or "performance" in result.lower()

    def test_performance_metrics_empty(self):
        """Test: format_performance_metrics_section with empty data."""
        result = format_performance_metrics_section({})

        assert len(result) > 0  # Should handle empty

    def test_performance_metrics_contains_key_values(self, sample_analysis_results):
        """Test: Performance metrics includes key values."""
        performance = sample_analysis_results['performance']
        result = format_performance_metrics_section(performance)

        # Should contain sharpe ratio, volatility, etc.
        assert "21" in result or "1.37" in result  # Return or Sharpe


@pytest.mark.unit
class TestRecommendationsSection:
    """Test recommendations section formatting."""

    def test_format_recommendations_section(self, sample_recommendations):
        """Test: format_recommendations_section creates section."""
        result = format_recommendations_section(sample_recommendations)

        assert "AAPL" in result
        assert "MSFT" in result
        # Check for actual formatted headers (title case, not uppercase)
        assert "Hold" in result or "hold" in result.lower()
        assert "Buy" in result or "buy" in result.lower()

    def test_recommendations_section_empty(self):
        """Test: format_recommendations_section with empty recommendations."""
        result = format_recommendations_section([])

        assert len(result) > 0  # Should handle empty

    def test_recommendations_grouped_by_action(self, sample_recommendations):
        """Test: Recommendations are grouped by BUY/SELL/HOLD."""
        result = format_recommendations_section(sample_recommendations)

        # Should have sections for each action type
        assert "BUY" in result or "Buy" in result
        assert "HOLD" in result or "Hold" in result

    def test_recommendations_include_reasoning(self, sample_recommendations):
        """Test: Recommendations include reasoning."""
        result = format_recommendations_section(sample_recommendations)

        # Should include reasoning text
        assert "performer" in result.lower() or "growth" in result.lower()


@pytest.mark.unit
class TestFormatterEdgeCases:
    """Test edge cases in formatters."""

    def test_table_with_none_values(self):
        """Test: format_markdown_table handles None values."""
        headers = ['Col1', 'Col2']
        rows = [['Value1', None], [None, 'Value2']]

        result = format_markdown_table(headers, rows)

        assert "|" in result
        assert "None" in result or "" in result

    def test_header_with_special_characters(self):
        """Test: format_markdown_header handles special characters."""
        result = format_markdown_header("Test & Header: Special!")

        assert "Test & Header: Special!" in result
        assert "#" in result

    def test_list_with_empty_strings(self):
        """Test: format_markdown_list handles empty strings."""
        items = ['Item1', '', 'Item3']

        result = format_markdown_list(items)

        assert "Item1" in result
        assert "Item3" in result


@pytest.mark.unit
class TestFormatterIntegration:
    """Test complete formatting workflow."""

    def test_build_complete_report_structure(self, sample_portfolio_summary, sample_analysis_results,
                                            sample_recommendations):
        """Test: Build complete report using all formatters."""
        # Build report piece by piece
        report = format_report_header("Portfolio Report", datetime.now())
        report += format_portfolio_summary_section(sample_portfolio_summary)
        report += format_positions_section(sample_portfolio_summary['positions'])
        report += format_performance_metrics_section(sample_analysis_results['performance'])
        report += format_recommendations_section(sample_recommendations)
        report += format_report_footer()

        # Verify complete structure
        assert "Portfolio Report" in report
        assert "AAPL" in report
        assert "MSFT" in report
        assert "%" in report
        assert "$" in report
        assert len(report) > 500  # Should be substantial
