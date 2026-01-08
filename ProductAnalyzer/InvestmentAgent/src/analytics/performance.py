"""
Performance Analytics - Portfolio returns, risk-adjusted metrics, drawdown analysis.
Calculates CAGR, volatility, Sharpe ratio, Sortino ratio, max drawdown.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from loguru import logger

from ..data.models import Transaction
from ..data.repositories import TransactionRepository
from ..data.database import get_database


class PerformanceAnalytics:
    """
    Analyzes portfolio performance over time.
    Calculates returns, risk-adjusted metrics, and drawdown statistics.
    """

    def __init__(self, db=None):
        """
        Initialize performance analytics.

        Args:
            db: Database instance (optional)
        """
        self.db = db or get_database()
        logger.info("Performance analytics initialized")

    def calculate_returns(
        self,
        current_value: float,
        total_cost: float,
        realized_gains: float = 0.0
    ) -> Dict[str, float]:
        """
        Calculate basic return metrics.

        Args:
            current_value: Current portfolio value
            total_cost: Total invested (cost basis)
            realized_gains: Realized gains from sells

        Returns:
            Dictionary with return metrics
        """
        if total_cost == 0:
            return {
                'total_return': 0.0,
                'total_return_percent': 0.0,
                'unrealized_return': 0.0,
                'unrealized_return_percent': 0.0,
                'realized_return': realized_gains,
                'realized_return_percent': 0.0
            }

        unrealized_return = current_value - total_cost
        unrealized_return_pct = (unrealized_return / total_cost) * 100

        total_return = unrealized_return + realized_gains
        total_return_pct = (total_return / total_cost) * 100

        realized_return_pct = (realized_gains / total_cost) * 100 if total_cost > 0 else 0

        return {
            'total_return': total_return,
            'total_return_percent': total_return_pct,
            'unrealized_return': unrealized_return,
            'unrealized_return_percent': unrealized_return_pct,
            'realized_return': realized_gains,
            'realized_return_percent': realized_return_pct
        }

    def calculate_cagr(
        self,
        beginning_value: float,
        ending_value: float,
        years: float
    ) -> float:
        """
        Calculate Compound Annual Growth Rate.

        Args:
            beginning_value: Initial portfolio value
            ending_value: Final portfolio value
            years: Number of years

        Returns:
            CAGR as decimal (e.g., 0.15 = 15%)
        """
        if beginning_value <= 0 or years <= 0:
            return 0.0

        try:
            cagr = (ending_value / beginning_value) ** (1 / years) - 1
            return cagr
        except (ValueError, ZeroDivisionError):
            return 0.0

    def calculate_time_weighted_return(
        self,
        portfolio_values: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Calculate time-weighted return (eliminates impact of cash flows).

        Args:
            portfolio_values: List of {date, value} dictionaries

        Returns:
            Dictionary with TWR metrics
        """
        if len(portfolio_values) < 2:
            return {'twr': 0.0, 'twr_percent': 0.0}

        # Sort by date
        sorted_values = sorted(portfolio_values, key=lambda x: x['date'])

        # Calculate period returns
        period_returns = []
        for i in range(1, len(sorted_values)):
            prev_value = sorted_values[i - 1]['value']
            curr_value = sorted_values[i]['value']

            if prev_value > 0:
                period_return = (curr_value / prev_value) - 1
                period_returns.append(period_return)

        # Compound period returns
        if not period_returns:
            return {'twr': 0.0, 'twr_percent': 0.0}

        twr = 1.0
        for ret in period_returns:
            twr *= (1 + ret)
        twr -= 1

        return {
            'twr': twr,
            'twr_percent': twr * 100
        }

    def calculate_volatility(
        self,
        returns: List[float],
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate annualized volatility (standard deviation of returns).

        Args:
            returns: List of periodic returns
            periods_per_year: Number of periods per year (252 for daily, 12 for monthly)

        Returns:
            Annualized volatility as decimal
        """
        if len(returns) < 2:
            return 0.0

        returns_array = np.array(returns)
        std_dev = np.std(returns_array, ddof=1)
        annualized_vol = std_dev * np.sqrt(periods_per_year)

        return float(annualized_vol)

    def calculate_sharpe_ratio(
        self,
        returns: List[float],
        risk_free_rate: float = 0.02,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate Sharpe Ratio (risk-adjusted return).

        Args:
            returns: List of periodic returns
            risk_free_rate: Annual risk-free rate (default 2%)
            periods_per_year: Number of periods per year

        Returns:
            Sharpe ratio
        """
        if len(returns) < 2:
            return 0.0

        returns_array = np.array(returns)
        mean_return = np.mean(returns_array)
        std_dev = np.std(returns_array, ddof=1)

        if std_dev == 0:
            return 0.0

        # Annualize mean return
        annualized_return = mean_return * periods_per_year

        # Excess return
        excess_return = annualized_return - risk_free_rate

        # Sharpe ratio
        sharpe = excess_return / (std_dev * np.sqrt(periods_per_year))

        return float(sharpe)

    def calculate_sortino_ratio(
        self,
        returns: List[float],
        risk_free_rate: float = 0.02,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate Sortino Ratio (downside risk-adjusted return).
        Only considers downside volatility.

        Args:
            returns: List of periodic returns
            risk_free_rate: Annual risk-free rate
            periods_per_year: Number of periods per year

        Returns:
            Sortino ratio
        """
        if len(returns) < 2:
            return 0.0

        returns_array = np.array(returns)
        mean_return = np.mean(returns_array)

        # Calculate downside deviation (only negative returns)
        negative_returns = returns_array[returns_array < 0]
        if len(negative_returns) == 0:
            return float('inf')  # No downside risk

        downside_std = np.std(negative_returns, ddof=1)

        if downside_std == 0:
            return 0.0

        # Annualize
        annualized_return = mean_return * periods_per_year
        excess_return = annualized_return - risk_free_rate

        sortino = excess_return / (downside_std * np.sqrt(periods_per_year))

        return float(sortino)

    def calculate_max_drawdown(
        self,
        portfolio_values: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate maximum drawdown and recovery metrics.

        Args:
            portfolio_values: List of {date, value} dictionaries

        Returns:
            Dictionary with drawdown metrics
        """
        if len(portfolio_values) < 2:
            return {
                'max_drawdown': 0.0,
                'max_drawdown_percent': 0.0,
                'max_drawdown_start': None,
                'max_drawdown_end': None,
                'max_drawdown_duration_days': 0,
                'current_drawdown': 0.0,
                'current_drawdown_percent': 0.0
            }

        # Sort by date
        sorted_values = sorted(portfolio_values, key=lambda x: x['date'])

        # Track running maximum and drawdowns
        running_max = sorted_values[0]['value']
        max_dd = 0.0
        max_dd_start_idx = 0
        max_dd_end_idx = 0

        for i, item in enumerate(sorted_values):
            value = item['value']

            if value > running_max:
                running_max = value
            else:
                # Calculate drawdown
                dd = (running_max - value) / running_max if running_max > 0 else 0

                if dd > max_dd:
                    max_dd = dd
                    max_dd_end_idx = i
                    # Find start of this drawdown (last peak)
                    for j in range(i, -1, -1):
                        if sorted_values[j]['value'] == running_max:
                            max_dd_start_idx = j
                            break

        # Current drawdown
        current_value = sorted_values[-1]['value']
        current_peak = max(item['value'] for item in sorted_values)
        current_dd = (current_peak - current_value) / current_peak if current_peak > 0 else 0

        # Duration
        if max_dd > 0:
            start_date = sorted_values[max_dd_start_idx]['date']
            end_date = sorted_values[max_dd_end_idx]['date']
            duration = (end_date - start_date).days
        else:
            start_date = None
            end_date = None
            duration = 0

        return {
            'max_drawdown': max_dd * (sorted_values[max_dd_start_idx]['value'] if max_dd > 0 else 0),
            'max_drawdown_percent': max_dd * 100,
            'max_drawdown_start': start_date,
            'max_drawdown_end': end_date,
            'max_drawdown_duration_days': duration,
            'current_drawdown': current_dd * current_peak,
            'current_drawdown_percent': current_dd * 100
        }

    def calculate_win_rate(
        self,
        returns: List[float]
    ) -> Dict[str, Any]:
        """
        Calculate win rate and related metrics.

        Args:
            returns: List of periodic returns

        Returns:
            Dictionary with win rate metrics
        """
        if not returns:
            return {
                'win_rate': 0.0,
                'win_count': 0,
                'loss_count': 0,
                'avg_win': 0.0,
                'avg_loss': 0.0,
                'win_loss_ratio': 0.0
            }

        returns_array = np.array(returns)
        wins = returns_array[returns_array > 0]
        losses = returns_array[returns_array < 0]

        win_count = len(wins)
        loss_count = len(losses)
        total_count = len(returns_array)

        win_rate = (win_count / total_count) * 100 if total_count > 0 else 0
        avg_win = np.mean(wins) if len(wins) > 0 else 0
        avg_loss = np.mean(losses) if len(losses) > 0 else 0
        win_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 0

        return {
            'win_rate': win_rate,
            'win_count': win_count,
            'loss_count': loss_count,
            'avg_win': float(avg_win),
            'avg_loss': float(avg_loss),
            'win_loss_ratio': float(win_loss_ratio)
        }

    def get_portfolio_inception_date(self) -> Optional[datetime]:
        """
        Get the date of the first transaction (portfolio inception).

        Returns:
            Datetime of first transaction or None
        """
        with self.db.session_scope() as session:
            transactions = TransactionRepository.get_all(
                session,
                transaction_type='BUY',
                limit=1
            )
            if transactions:
                # Get oldest transaction
                oldest = min(transactions, key=lambda t: t.transaction_date)
                return oldest.transaction_date
            return None

    def calculate_holding_period(
        self,
        inception_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Calculate portfolio holding period metrics.

        Args:
            inception_date: Optional inception date (will fetch if not provided)

        Returns:
            Dictionary with holding period metrics
        """
        if inception_date is None:
            inception_date = self.get_portfolio_inception_date()

        if inception_date is None:
            return {
                'inception_date': None,
                'holding_period_days': 0,
                'holding_period_years': 0.0
            }

        today = datetime.utcnow()
        holding_days = (today - inception_date).days
        holding_years = holding_days / 365.25

        return {
            'inception_date': inception_date,
            'holding_period_days': holding_days,
            'holding_period_years': holding_years
        }

    def analyze_performance(
        self,
        current_value: float,
        total_cost: float,
        realized_gains: float = 0.0,
        portfolio_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Comprehensive performance analysis.

        Args:
            current_value: Current portfolio value
            total_cost: Total invested
            realized_gains: Realized gains from sells
            portfolio_history: Optional list of {date, value} for time-series analysis

        Returns:
            Dictionary with all performance metrics
        """
        logger.info("Running comprehensive performance analysis")

        # Basic returns
        returns_metrics = self.calculate_returns(current_value, total_cost, realized_gains)

        # Holding period
        holding_metrics = self.calculate_holding_period()

        # CAGR
        cagr = 0.0
        if holding_metrics['holding_period_years'] > 0:
            cagr = self.calculate_cagr(
                total_cost,
                current_value + realized_gains,
                holding_metrics['holding_period_years']
            )

        result = {
            **returns_metrics,
            **holding_metrics,
            'cagr': cagr,
            'cagr_percent': cagr * 100
        }

        # Time-series metrics (if history provided)
        if portfolio_history and len(portfolio_history) >= 2:
            # Calculate daily returns
            sorted_history = sorted(portfolio_history, key=lambda x: x['date'])
            daily_returns = []
            for i in range(1, len(sorted_history)):
                prev_val = sorted_history[i - 1]['value']
                curr_val = sorted_history[i]['value']
                if prev_val > 0:
                    daily_returns.append((curr_val / prev_val) - 1)

            if daily_returns:
                result['volatility'] = self.calculate_volatility(daily_returns)
                result['volatility_percent'] = result['volatility'] * 100
                result['sharpe_ratio'] = self.calculate_sharpe_ratio(daily_returns)
                result['sortino_ratio'] = self.calculate_sortino_ratio(daily_returns)

                # Drawdown analysis
                drawdown_metrics = self.calculate_max_drawdown(portfolio_history)
                result.update(drawdown_metrics)

                # Win rate
                win_metrics = self.calculate_win_rate(daily_returns)
                result.update(win_metrics)

        logger.success(f"Performance analysis complete: CAGR={cagr*100:.2f}%, Total Return={returns_metrics['total_return_percent']:.2f}%")

        return result
