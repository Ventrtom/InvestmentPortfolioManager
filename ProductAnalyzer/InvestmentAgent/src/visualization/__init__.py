"""
Visualization module.

Provides chart generation functionality:
- ChartGenerator: Base chart class
- PortfolioChartGenerator: Portfolio composition charts
- PerformanceChartGenerator: Performance and returns charts
"""

from .charts import ChartGenerator
from .portfolio_charts import PortfolioChartGenerator
from .performance_charts import PerformanceChartGenerator

__all__ = [
    'ChartGenerator',
    'PortfolioChartGenerator',
    'PerformanceChartGenerator',
]
