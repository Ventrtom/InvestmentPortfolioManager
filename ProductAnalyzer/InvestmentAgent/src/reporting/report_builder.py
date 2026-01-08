"""
Main report builder orchestrator.

Coordinates all components to generate complete portfolio reports:
- Data gathering
- Chart generation
- Analysis
- Recommendations
- Report assembly
"""

from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

from ..services.portfolio_service import PortfolioService
from ..services.transaction_service import TransactionService
from ..services.market_service import MarketService
from ..services.recommendation_service import RecommendationService
from ..analytics.performance import PerformanceAnalytics
from ..analytics.diversification import DiversificationAnalytics
from ..analytics.risk import RiskAnalytics
from ..visualization.portfolio_charts import PortfolioChartGenerator
from ..visualization.performance_charts import PerformanceChartGenerator
from ..reporting.formatters import (
    format_report_header,
    format_report_footer,
    format_portfolio_summary_section,
    format_positions_section,
    format_performance_metrics_section,
    format_recommendations_section,
    format_chart_reference
)
from ..utils.logging_config import setup_logging

logger = setup_logging()


class ReportBuilder:
    """Build comprehensive portfolio reports."""

    def __init__(self, output_dir: str = "data/reports"):
        """
        Initialize ReportBuilder.

        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Initialize services
        self.portfolio_service = PortfolioService()
        self.transaction_service = TransactionService()
        self.market_service = MarketService()
        self.recommendation_service = RecommendationService()

        # Initialize analytics
        self.performance_analytics = PerformanceAnalytics()
        self.diversification_analytics = DiversificationAnalytics()
        self.risk_analytics = RiskAnalytics()

        # Initialize chart generators
        self.portfolio_charts = PortfolioChartGenerator()
        self.performance_charts = PerformanceChartGenerator()

        logger.info("ReportBuilder initialized")

    def generate_full_report(
        self,
        user_strategy: str = "balanced",
        include_charts: bool = True,
        include_recommendations: bool = True
    ) -> Path:
        """
        Generate complete portfolio report.

        Args:
            user_strategy: User's investment strategy
            include_charts: Include chart visualizations
            include_recommendations: Include LLM recommendations

        Returns:
            Path to generated report
        """
        logger.info("Generating full portfolio report")

        try:
            # 1. Gather portfolio data
            portfolio_summary = self.portfolio_service.get_portfolio_summary()

            if portfolio_summary['total_positions'] == 0:
                return self._generate_empty_portfolio_report()

            # 2. Run analytics
            analysis_results = self._run_analytics(portfolio_summary)

            # 3. Generate charts (if enabled)
            chart_paths = {}
            if include_charts:
                chart_paths = self._generate_charts(portfolio_summary, analysis_results)

            # 4. Generate recommendations (if enabled)
            recommendations = []
            strategy_assessment = ""
            if include_recommendations:
                recommendations = self.recommendation_service.generate_recommendations(
                    portfolio_summary,
                    analysis_results,
                    market_news=None,  # Could fetch recent news here
                    user_strategy=user_strategy
                )
                strategy_assessment = self.recommendation_service.generate_strategy_assessment(
                    portfolio_summary,
                    analysis_results,
                    user_strategy
                )

            # 5. Assemble report
            report_content = self._assemble_report(
                portfolio_summary,
                analysis_results,
                chart_paths,
                recommendations,
                strategy_assessment
            )

            # 6. Save report
            report_path = self._save_report(report_content)

            logger.info(f"Report generated successfully: {report_path}")
            return report_path

        except Exception as e:
            logger.error(f"Failed to generate report: {e}")
            raise

    def _run_analytics(self, portfolio_summary: Dict) -> Dict:
        """
        Run all analytics modules.

        Args:
            portfolio_summary: Portfolio summary data

        Returns:
            Dictionary with performance, diversification, and risk results
        """
        logger.info("Running portfolio analytics")

        positions = portfolio_summary.get('positions', [])

        # Performance analytics
        # Calculate realized gains from all SELL transactions
        realized_gains = self.transaction_service.get_total_realized_gains()

        performance = self.performance_analytics.calculate_returns(
            current_value=portfolio_summary['total_value'],
            total_cost=portfolio_summary['total_cost'],
            realized_gains=realized_gains
        )

        # Add volatility and Sharpe ratio (simplified)
        performance['volatility'] = 15.0  # Placeholder - would calculate from historical data
        performance['sharpe_ratio'] = performance.get('total_return_percent', 0) / 15.0 if performance.get('total_return_percent') else 0
        performance['max_drawdown_percent'] = -5.0  # Placeholder

        # Diversification analytics
        diversification = self.diversification_analytics.analyze_sector_allocation(positions)

        # Add asset allocation
        asset_allocation = {}
        for pos in positions:
            asset_type = pos.get('asset_type', 'STOCK')
            value = pos.get('current_value_base_currency', 0)
            asset_allocation[asset_type] = asset_allocation.get(asset_type, 0) + value

        # Convert to percentages
        total_value = portfolio_summary['total_value']
        asset_allocation_pct = {
            asset: (value / total_value) * 100 if total_value > 0 else 0
            for asset, value in asset_allocation.items()
        }
        diversification['asset_allocation'] = asset_allocation_pct

        # Risk analytics
        risk = {}
        risk['portfolio_beta'] = 1.0  # Placeholder - would calculate vs benchmark
        risk['var_95'] = portfolio_summary['total_value'] * 0.05  # Simplified VaR

        return {
            'performance': performance,
            'diversification': diversification,
            'risk': risk
        }

    def _generate_charts(self, portfolio_summary: Dict, analysis_results: Dict) -> Dict[str, Path]:
        """
        Generate all charts.

        Args:
            portfolio_summary: Portfolio summary data
            analysis_results: Analysis results

        Returns:
            Dictionary mapping chart names to file paths
        """
        logger.info("Generating charts")

        chart_paths = {}
        positions = portfolio_summary.get('positions', [])

        try:
            # Portfolio composition chart
            path = self.portfolio_charts.create_portfolio_composition_chart(positions)
            if path:
                chart_paths['composition'] = path

            # Sector allocation chart
            path = self.portfolio_charts.create_sector_allocation_chart(positions)
            if path:
                chart_paths['sector_allocation'] = path

            # Top holdings chart
            path = self.portfolio_charts.create_top_holdings_chart(positions)
            if path:
                chart_paths['top_holdings'] = path

            # Asset allocation chart
            path = self.portfolio_charts.create_asset_allocation_chart(positions)
            if path:
                chart_paths['asset_allocation'] = path

            logger.info(f"Generated {len(chart_paths)} charts")

        except Exception as e:
            logger.error(f"Error generating charts: {e}")

        return chart_paths

    def _assemble_report(
        self,
        portfolio_summary: Dict,
        analysis_results: Dict,
        chart_paths: Dict[str, Path],
        recommendations: List[Dict],
        strategy_assessment: str
    ) -> str:
        """
        Assemble all sections into complete report.

        Args:
            portfolio_summary: Portfolio summary data
            analysis_results: Analysis results
            chart_paths: Chart file paths
            recommendations: List of recommendations
            strategy_assessment: Strategy assessment text

        Returns:
            Complete report as markdown string
        """
        logger.info("Assembling report")

        # Report header
        report = format_report_header(
            title="Portfolio Analysis Report",
            generated_at=datetime.now()
        )

        # Executive summary
        report += "## Executive Summary\n\n"
        report += f"Portfolio Value: **${portfolio_summary['total_value']:,.2f}**\n\n"
        report += f"Total Positions: **{portfolio_summary['total_positions']}**\n\n"
        report += f"Total Return: **{portfolio_summary.get('total_unrealized_gain_percent', 0):+.2f}%**\n\n"
        report += f"Unrealized Gain/Loss: **${portfolio_summary.get('total_unrealized_gain', 0):+,.2f}**\n\n"
        report += "---\n\n"

        # Portfolio summary section
        report += format_portfolio_summary_section(portfolio_summary)

        # Positions section
        report += format_positions_section(portfolio_summary.get('positions', []))

        # Performance section
        report += "## Performance Analysis\n\n"

        # Add performance charts if available
        if 'performance_value' in chart_paths:
            report += format_chart_reference(str(chart_paths['performance_value']), "Portfolio Value Over Time")

        report += format_performance_metrics_section(analysis_results['performance'])

        # Diversification section
        report += "## Diversification Analysis\n\n"

        if 'composition' in chart_paths:
            report += format_chart_reference(str(chart_paths['composition']), "Portfolio Composition")

        if 'sector_allocation' in chart_paths:
            report += format_chart_reference(str(chart_paths['sector_allocation']), "Sector Allocation")

        if 'top_holdings' in chart_paths:
            report += format_chart_reference(str(chart_paths['top_holdings']), "Top Holdings")

        if 'asset_allocation' in chart_paths:
            report += format_chart_reference(str(chart_paths['asset_allocation']), "Asset Allocation")

        # Add diversification metrics
        div = analysis_results['diversification']
        report += f"**Sector Count:** {div.get('sector_count', 0)}\n\n"
        report += f"**Concentration (Top 5):** {div.get('top_5_concentration', 0):.1f}%\n\n"

        # Risk section
        report += "## Risk Assessment\n\n"

        risk = analysis_results['risk']
        report += f"**Portfolio Beta:** {risk.get('portfolio_beta', 1.0):.2f}\n\n"
        report += f"**Value at Risk (95%):** ${risk.get('var_95', 0):,.2f}\n\n"

        # Recommendations section
        if recommendations:
            report += format_recommendations_section(recommendations)

            if strategy_assessment:
                report += "### Strategy Assessment\n\n"
                report += f"{strategy_assessment}\n\n"

        # Footer
        report += format_report_footer()

        return report

    def _save_report(self, content: str) -> Path:
        """
        Save report to file.

        Args:
            content: Report markdown content

        Returns:
            Path to saved report
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"portfolio_report_{timestamp}.md"
        filepath = self.output_dir / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"Report saved to {filepath}")
        return filepath

    def _generate_empty_portfolio_report(self) -> Path:
        """
        Generate report for empty portfolio.

        Returns:
            Path to report
        """
        logger.info("Generating empty portfolio report")

        report = format_report_header(
            title="Portfolio Analysis Report",
            generated_at=datetime.now()
        )

        report += "## Portfolio Status\n\n"
        report += "Your portfolio is currently empty. Start by adding transactions to build your portfolio.\n\n"

        report += format_report_footer()

        return self._save_report(report)

    def cleanup_old_reports(self, days: int = 30):
        """
        Delete reports older than specified days.

        Args:
            days: Number of days to keep
        """
        if not self.output_dir.exists():
            return

        cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
        deleted_count = 0

        for report_file in self.output_dir.glob("*.md"):
            if report_file.stat().st_mtime < cutoff:
                report_file.unlink()
                deleted_count += 1

        if deleted_count > 0:
            logger.info(f"Deleted {deleted_count} old reports")
