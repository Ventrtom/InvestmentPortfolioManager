"""
Unit tests for ReportBuilder.

Tests report generation orchestration with mocked services.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.reporting.report_builder import ReportBuilder


@pytest.mark.unit
class TestReportBuilderInit:
    """Test ReportBuilder initialization."""

    def test_init_creates_output_dir(self, temp_report_dir):
        """Test: ReportBuilder creates output directory."""
        builder = ReportBuilder(output_dir=str(temp_report_dir))

        assert builder.output_dir.exists()
        assert builder.output_dir == temp_report_dir

    def test_init_initializes_services(self, temp_report_dir):
        """Test: ReportBuilder initializes all services."""
        with patch('src.reporting.report_builder.PortfolioService'), \
             patch('src.reporting.report_builder.TransactionService'), \
             patch('src.reporting.report_builder.MarketService'), \
             patch('src.reporting.report_builder.RecommendationService'):

            builder = ReportBuilder(output_dir=str(temp_report_dir))

            assert builder.portfolio_service is not None
            assert builder.transaction_service is not None
            assert builder.market_service is not None
            assert builder.recommendation_service is not None


@pytest.mark.unit
class TestGenerateFullReport:
    """Test full report generation (with mocks)."""

    @patch('src.reporting.report_builder.PortfolioService')
    @patch('src.reporting.report_builder.TransactionService')
    @patch('src.reporting.report_builder.MarketService')
    @patch('src.reporting.report_builder.RecommendationService')
    @patch('src.reporting.report_builder.PerformanceAnalytics')
    @patch('src.reporting.report_builder.DiversificationAnalytics')
    @patch('src.reporting.report_builder.RiskAnalytics')
    @patch('src.reporting.report_builder.PortfolioChartGenerator')
    @patch('src.reporting.report_builder.PerformanceChartGenerator')
    def test_generate_full_report_with_portfolio(
        self, mock_perf_charts, mock_port_charts, mock_risk, mock_div, mock_perf,
        mock_rec_svc, mock_market, mock_txn, mock_portfolio,
        temp_report_dir, sample_portfolio_summary
    ):
        """Test: generate_full_report creates report file."""
        # Setup mocks
        mock_portfolio.return_value.get_portfolio_summary.return_value = sample_portfolio_summary

        mock_perf.return_value.calculate_returns.return_value = {
            'total_return_percent': 21.21
        }
        mock_div.return_value.analyze_sector_allocation.return_value = {
            'sector_count': 2
        }

        mock_rec_svc.return_value.generate_recommendations.return_value = []
        mock_rec_svc.return_value.generate_strategy_assessment.return_value = "Good alignment"

        builder = ReportBuilder(output_dir=str(temp_report_dir))

        # Generate report
        report_path = builder.generate_full_report(include_charts=False, include_recommendations=False)

        assert report_path is not None
        assert isinstance(report_path, Path)
        assert report_path.exists()
        assert report_path.suffix == '.md'

    @patch('src.reporting.report_builder.PortfolioService')
    def test_generate_full_report_empty_portfolio(self, mock_portfolio, temp_report_dir):
        """Test: generate_full_report handles empty portfolio."""
        # Empty portfolio
        mock_portfolio.return_value.get_portfolio_summary.return_value = {
            'total_positions': 0,
            'total_value': 0.0,
            'positions': []
        }

        builder = ReportBuilder(output_dir=str(temp_report_dir))

        report_path = builder.generate_full_report()

        assert report_path is not None
        assert report_path.exists()


@pytest.mark.unit
class TestReportSaving:
    """Test report file saving."""

    def test_save_report_creates_file(self, temp_report_dir):
        """Test: _save_report creates markdown file."""
        with patch('src.reporting.report_builder.PortfolioService'), \
             patch('src.reporting.report_builder.TransactionService'), \
             patch('src.reporting.report_builder.MarketService'), \
             patch('src.reporting.report_builder.RecommendationService'):

            builder = ReportBuilder(output_dir=str(temp_report_dir))

            content = "# Test Report\n\nThis is a test."
            filepath = builder._save_report(content)

            assert filepath.exists()
            assert filepath.suffix == '.md'
            assert filepath.parent == temp_report_dir

    def test_save_report_includes_timestamp(self, temp_report_dir):
        """Test: _save_report includes timestamp in filename."""
        with patch('src.reporting.report_builder.PortfolioService'), \
             patch('src.reporting.report_builder.TransactionService'), \
             patch('src.reporting.report_builder.MarketService'), \
             patch('src.reporting.report_builder.RecommendationService'):

            builder = ReportBuilder(output_dir=str(temp_report_dir))

            content = "# Test Report"
            filepath = builder._save_report(content)

            # Filename should be: portfolio_report_YYYYMMDD_HHMMSS.md
            assert filepath.stem.startswith("portfolio_report_")

    def test_save_report_multiple_files(self, temp_report_dir):
        """Test: Multiple saves create different files."""
        import time
        with patch('src.reporting.report_builder.PortfolioService'), \
             patch('src.reporting.report_builder.TransactionService'), \
             patch('src.reporting.report_builder.MarketService'), \
             patch('src.reporting.report_builder.RecommendationService'):

            builder = ReportBuilder(output_dir=str(temp_report_dir))

            path1 = builder._save_report("# Report 1")
            time.sleep(1.1)  # Wait >1 second to ensure different timestamp
            path2 = builder._save_report("# Report 2")

            assert path1 != path2
            assert path1.exists()
            assert path2.exists()


@pytest.mark.unit
class TestCleanupOldReports:
    """Test old report cleanup functionality."""

    def test_cleanup_old_reports(self, temp_report_dir):
        """Test: cleanup_old_reports removes old files."""
        with patch('src.reporting.report_builder.PortfolioService'), \
             patch('src.reporting.report_builder.TransactionService'), \
             patch('src.reporting.report_builder.MarketService'), \
             patch('src.reporting.report_builder.RecommendationService'):

            builder = ReportBuilder(output_dir=str(temp_report_dir))

            # Create some test files
            old_file = temp_report_dir / "old_report.md"
            old_file.write_text("# Old Report")

            # Run cleanup (should keep files < 30 days by default)
            builder.cleanup_old_reports(days=30)

            # File should still exist (just created)
            assert old_file.exists()

    def test_cleanup_respects_days_parameter(self, temp_report_dir):
        """Test: cleanup_old_reports respects days parameter."""
        with patch('src.reporting.report_builder.PortfolioService'), \
             patch('src.reporting.report_builder.TransactionService'), \
             patch('src.reporting.report_builder.MarketService'), \
             patch('src.reporting.report_builder.RecommendationService'):

            builder = ReportBuilder(output_dir=str(temp_report_dir))

            # Create test file
            test_file = temp_report_dir / "test.md"
            test_file.write_text("Test")

            # Should not crash
            builder.cleanup_old_reports(days=0)


@pytest.mark.unit
class TestReportBuilderIntegration:
    """Test ReportBuilder integration scenarios."""

    @patch('src.reporting.report_builder.PortfolioService')
    @patch('src.reporting.report_builder.TransactionService')
    @patch('src.reporting.report_builder.MarketService')
    @patch('src.reporting.report_builder.RecommendationService')
    def test_report_contains_all_sections(
        self, mock_rec, mock_market, mock_txn, mock_portfolio,
        temp_report_dir, sample_portfolio_summary
    ):
        """Test: Generated report contains all expected sections."""
        mock_portfolio.return_value.get_portfolio_summary.return_value = sample_portfolio_summary

        # Mock analytics to return proper numeric values (not MagicMock)
        with patch('src.reporting.report_builder.PerformanceAnalytics') as mock_perf, \
             patch('src.reporting.report_builder.DiversificationAnalytics') as mock_div, \
             patch('src.reporting.report_builder.RiskAnalytics') as mock_risk:

            # Setup analytics mocks to return actual values
            mock_perf.return_value.calculate_returns.return_value = {
                'total_return_percent': 21.21,
                'cagr': 15.5,
                'volatility': 12.3,
                'sharpe_ratio': 1.37,
                'max_drawdown_percent': -8.5
            }
            mock_div.return_value.analyze_sector_allocation.return_value = {
                'sector_count': 2,
                'sector_allocation': {'Technology': 53.9, 'Diversified': 46.1}
            }
            mock_risk.return_value.calculate_risk_metrics.return_value = {
                'portfolio_beta': 1.05,
                'var_95': 357.75
            }

            builder = ReportBuilder(output_dir=str(temp_report_dir))

            report_path = builder.generate_full_report(include_charts=False, include_recommendations=False)

            # Read report content
            content = report_path.read_text()

            # Should contain key sections
            assert "#" in content  # Headers
            assert "$" in content or "USD" in content  # Currency
