"""
Benchmarking Analytics - Compare portfolio performance against market indices.
Supports S&P 500, FTSE 100, NASDAQ, and custom benchmarks.
"""

from typing import Dict, Any, List, Optional
import numpy as np
from datetime import datetime, timedelta
from loguru import logger

from ..services.market_service import MarketService


class BenchmarkingAnalytics:
    """
    Compares portfolio performance against market benchmarks.
    Calculates relative performance, tracking error, and information ratio.
    """

    # Popular benchmark indices
    BENCHMARKS = {
        'SP500': '^GSPC',      # S&P 500
        'NASDAQ': '^IXIC',     # NASDAQ Composite
        'DOWJONES': '^DJI',    # Dow Jones Industrial Average
        'FTSE100': '^FTSE',    # FTSE 100 (UK)
        'DAX': '^GDAXI',       # DAX (Germany)
        'NIKKEI': '^N225',     # Nikkei 225 (Japan)
        'EUROSTOXX': '^STOXX50E',  # Euro Stoxx 50
    }

    def __init__(self, market_service: Optional[MarketService] = None):
        """
        Initialize benchmarking analytics.

        Args:
            market_service: Market service instance (optional)
        """
        self.market_service = market_service or MarketService()
        logger.info("Benchmarking analytics initialized")

    def get_benchmark_returns(
        self,
        benchmark_symbol: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[float]:
        """
        Fetch historical returns for a benchmark index.

        Args:
            benchmark_symbol: Benchmark ticker symbol
            start_date: Start date
            end_date: End date

        Returns:
            List of daily returns
        """
        try:
            # Fetch historical prices
            prices_df = self.market_service.yahoo.get_historical_prices(
                benchmark_symbol,
                start_date=start_date,
                end_date=end_date
            )

            if prices_df.empty:
                logger.warning(f"No data for benchmark {benchmark_symbol}")
                return []

            # Calculate daily returns
            prices = prices_df['Close'].values
            returns = []
            for i in range(1, len(prices)):
                ret = (prices[i] / prices[i-1]) - 1
                returns.append(ret)

            return returns

        except Exception as e:
            logger.error(f"Failed to fetch benchmark returns for {benchmark_symbol}: {e}")
            return []

    def calculate_relative_return(
        self,
        portfolio_return: float,
        benchmark_return: float
    ) -> float:
        """
        Calculate relative return (portfolio vs benchmark).

        Args:
            portfolio_return: Portfolio return
            benchmark_return: Benchmark return

        Returns:
            Relative return (portfolio - benchmark)
        """
        return portfolio_return - benchmark_return

    def calculate_tracking_error(
        self,
        portfolio_returns: List[float],
        benchmark_returns: List[float],
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate tracking error (volatility of excess returns).

        Args:
            portfolio_returns: Portfolio returns
            benchmark_returns: Benchmark returns
            periods_per_year: Periods per year for annualization

        Returns:
            Annualized tracking error
        """
        if len(portfolio_returns) != len(benchmark_returns) or len(portfolio_returns) < 2:
            return 0.0

        portfolio = np.array(portfolio_returns)
        benchmark = np.array(benchmark_returns)

        # Calculate excess returns
        excess_returns = portfolio - benchmark

        # Tracking error = std dev of excess returns
        tracking_error = np.std(excess_returns, ddof=1) * np.sqrt(periods_per_year)

        return float(tracking_error)

    def calculate_information_ratio(
        self,
        portfolio_returns: List[float],
        benchmark_returns: List[float],
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate Information Ratio (risk-adjusted excess return).
        IR = (Portfolio_Return - Benchmark_Return) / Tracking_Error

        Args:
            portfolio_returns: Portfolio returns
            benchmark_returns: Benchmark returns
            periods_per_year: Periods per year

        Returns:
            Information ratio
        """
        if len(portfolio_returns) != len(benchmark_returns) or len(portfolio_returns) < 2:
            return 0.0

        portfolio = np.array(portfolio_returns)
        benchmark = np.array(benchmark_returns)

        # Excess returns
        excess_returns = portfolio - benchmark

        # Annualized excess return
        mean_excess = np.mean(excess_returns) * periods_per_year

        # Tracking error
        tracking_error = self.calculate_tracking_error(
            portfolio_returns,
            benchmark_returns,
            periods_per_year
        )

        if tracking_error == 0:
            return 0.0

        information_ratio = mean_excess / tracking_error

        return float(information_ratio)

    def calculate_up_down_capture(
        self,
        portfolio_returns: List[float],
        benchmark_returns: List[float]
    ) -> Dict[str, float]:
        """
        Calculate up-capture and down-capture ratios.
        Measures portfolio performance in up/down markets.

        Args:
            portfolio_returns: Portfolio returns
            benchmark_returns: Benchmark returns

        Returns:
            Dictionary with up_capture and down_capture ratios
        """
        if len(portfolio_returns) != len(benchmark_returns) or len(portfolio_returns) < 2:
            return {'up_capture': 0.0, 'down_capture': 0.0}

        portfolio = np.array(portfolio_returns)
        benchmark = np.array(benchmark_returns)

        # Up markets (benchmark positive)
        up_mask = benchmark > 0
        if np.any(up_mask):
            portfolio_up = portfolio[up_mask].mean()
            benchmark_up = benchmark[up_mask].mean()
            up_capture = (portfolio_up / benchmark_up) if benchmark_up != 0 else 0
        else:
            up_capture = 0.0

        # Down markets (benchmark negative)
        down_mask = benchmark < 0
        if np.any(down_mask):
            portfolio_down = portfolio[down_mask].mean()
            benchmark_down = benchmark[down_mask].mean()
            down_capture = (portfolio_down / benchmark_down) if benchmark_down != 0 else 0
        else:
            down_capture = 0.0

        return {
            'up_capture': float(up_capture),
            'up_capture_percent': float(up_capture) * 100,
            'down_capture': float(down_capture),
            'down_capture_percent': float(down_capture) * 100
        }

    def compare_to_benchmark(
        self,
        portfolio_return: float,
        portfolio_returns: Optional[List[float]] = None,
        benchmark_name: str = 'SP500',
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Compare portfolio to a benchmark index.

        Args:
            portfolio_return: Total portfolio return (as decimal)
            portfolio_returns: Historical portfolio returns (optional)
            benchmark_name: Benchmark identifier (SP500, NASDAQ, etc.)
            start_date: Start date for comparison
            end_date: End date for comparison

        Returns:
            Dictionary with comparison metrics
        """
        logger.info(f"Comparing portfolio to {benchmark_name}")

        # Get benchmark symbol
        benchmark_symbol = self.BENCHMARKS.get(benchmark_name)
        if not benchmark_symbol:
            logger.error(f"Unknown benchmark: {benchmark_name}")
            return {'error': f'Unknown benchmark: {benchmark_name}'}

        # Default date range if not provided
        if end_date is None:
            end_date = datetime.utcnow()
        if start_date is None:
            start_date = end_date - timedelta(days=365)  # 1 year

        result = {
            'benchmark_name': benchmark_name,
            'benchmark_symbol': benchmark_symbol,
            'start_date': start_date,
            'end_date': end_date
        }

        # Fetch benchmark returns
        benchmark_returns = self.get_benchmark_returns(
            benchmark_symbol,
            start_date,
            end_date
        )

        if not benchmark_returns:
            result['error'] = f'Could not fetch benchmark data for {benchmark_symbol}'
            return result

        # Calculate benchmark total return
        benchmark_total_return = np.prod([1 + r for r in benchmark_returns]) - 1
        result['benchmark_return'] = benchmark_total_return
        result['benchmark_return_percent'] = benchmark_total_return * 100

        # Portfolio return
        result['portfolio_return'] = portfolio_return
        result['portfolio_return_percent'] = portfolio_return * 100

        # Relative return
        relative_return = self.calculate_relative_return(portfolio_return, benchmark_total_return)
        result['relative_return'] = relative_return
        result['relative_return_percent'] = relative_return * 100

        # Outperformance
        result['outperformed'] = relative_return > 0

        # Time-series metrics (if portfolio returns provided)
        if portfolio_returns and len(portfolio_returns) == len(benchmark_returns):
            # Tracking error
            result['tracking_error'] = self.calculate_tracking_error(
                portfolio_returns,
                benchmark_returns
            )
            result['tracking_error_percent'] = result['tracking_error'] * 100

            # Information ratio
            result['information_ratio'] = self.calculate_information_ratio(
                portfolio_returns,
                benchmark_returns
            )

            # Up/Down capture
            capture_ratios = self.calculate_up_down_capture(
                portfolio_returns,
                benchmark_returns
            )
            result.update(capture_ratios)

        logger.success(
            f"Benchmark comparison complete: {benchmark_name} return={benchmark_total_return*100:.2f}%, "
            f"relative={relative_return*100:+.2f}%"
        )

        return result

    def compare_to_multiple_benchmarks(
        self,
        portfolio_return: float,
        portfolio_returns: Optional[List[float]] = None,
        benchmarks: Optional[List[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Compare portfolio to multiple benchmarks.

        Args:
            portfolio_return: Total portfolio return
            portfolio_returns: Historical returns (optional)
            benchmarks: List of benchmark names (defaults to SP500, NASDAQ, FTSE100)
            start_date: Start date
            end_date: End date

        Returns:
            Dictionary with comparison for each benchmark
        """
        if benchmarks is None:
            benchmarks = ['SP500', 'NASDAQ', 'FTSE100']

        logger.info(f"Comparing portfolio to {len(benchmarks)} benchmarks")

        comparisons = {}
        for benchmark_name in benchmarks:
            comparison = self.compare_to_benchmark(
                portfolio_return,
                portfolio_returns,
                benchmark_name,
                start_date,
                end_date
            )
            comparisons[benchmark_name] = comparison

        # Summarize
        outperformed_count = sum(
            1 for comp in comparisons.values()
            if comp.get('outperformed', False)
        )

        summary = {
            'benchmarks': comparisons,
            'total_benchmarks': len(benchmarks),
            'outperformed_count': outperformed_count,
            'outperformance_rate': (outperformed_count / len(benchmarks)) * 100 if benchmarks else 0
        }

        logger.success(
            f"Multi-benchmark comparison complete: outperformed {outperformed_count}/{len(benchmarks)}"
        )

        return summary
