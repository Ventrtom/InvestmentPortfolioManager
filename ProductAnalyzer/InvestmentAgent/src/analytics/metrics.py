"""
Common Metrics - Reusable financial calculations and statistical functions.
Provides utility functions for returns, ratios, and statistical analysis.
"""

from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd
from datetime import datetime, timedelta


def calculate_simple_return(
    beginning_value: float,
    ending_value: float
) -> float:
    """
    Calculate simple return.

    Args:
        beginning_value: Starting value
        ending_value: Ending value

    Returns:
        Simple return as decimal
    """
    if beginning_value == 0:
        return 0.0

    return (ending_value - beginning_value) / beginning_value


def calculate_log_return(
    beginning_value: float,
    ending_value: float
) -> float:
    """
    Calculate logarithmic return.

    Args:
        beginning_value: Starting value
        ending_value: Ending value

    Returns:
        Log return
    """
    if beginning_value <= 0 or ending_value <= 0:
        return 0.0

    return np.log(ending_value / beginning_value)


def annualize_return(
    return_value: float,
    periods: int,
    periods_per_year: int = 252
) -> float:
    """
    Annualize a return.

    Args:
        return_value: Periodic return
        periods: Number of periods
        periods_per_year: Periods per year (252 for daily, 12 for monthly)

    Returns:
        Annualized return
    """
    if periods == 0:
        return 0.0

    # Compound return over period
    compound_return = (1 + return_value) ** (periods_per_year / periods) - 1

    return compound_return


def calculate_moving_average(
    values: List[float],
    window: int
) -> List[float]:
    """
    Calculate simple moving average.

    Args:
        values: List of values
        window: Window size

    Returns:
        List of moving averages
    """
    if len(values) < window:
        return []

    return list(pd.Series(values).rolling(window=window).mean())


def calculate_exponential_moving_average(
    values: List[float],
    span: int
) -> List[float]:
    """
    Calculate exponential moving average.

    Args:
        values: List of values
        span: Span for EMA

    Returns:
        List of EMA values
    """
    if not values:
        return []

    return list(pd.Series(values).ewm(span=span, adjust=False).mean())


def calculate_rsi(
    prices: List[float],
    period: int = 14
) -> float:
    """
    Calculate Relative Strength Index.

    Args:
        prices: List of prices
        period: RSI period

    Returns:
        RSI value (0-100)
    """
    if len(prices) < period + 1:
        return 50.0  # Neutral

    # Calculate price changes
    price_changes = np.diff(prices)

    # Separate gains and losses
    gains = np.where(price_changes > 0, price_changes, 0)
    losses = np.where(price_changes < 0, -price_changes, 0)

    # Average gains and losses
    avg_gain = np.mean(gains[-period:])
    avg_loss = np.mean(losses[-period:])

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    return float(rsi)


def calculate_percentile_rank(
    value: float,
    distribution: List[float]
) -> float:
    """
    Calculate percentile rank of value in distribution.

    Args:
        value: Value to rank
        distribution: Distribution of values

    Returns:
        Percentile rank (0-100)
    """
    if not distribution:
        return 50.0

    below = sum(1 for v in distribution if v < value)
    total = len(distribution)

    percentile = (below / total) * 100

    return percentile


def calculate_z_score(
    value: float,
    mean: float,
    std_dev: float
) -> float:
    """
    Calculate z-score (standard score).

    Args:
        value: Value to score
        mean: Distribution mean
        std_dev: Distribution standard deviation

    Returns:
        Z-score
    """
    if std_dev == 0:
        return 0.0

    return (value - mean) / std_dev


def calculate_portfolio_weights(
    positions: List[Dict[str, Any]],
    value_key: str = 'current_value_base_currency'
) -> Dict[str, float]:
    """
    Calculate portfolio weights for each position.

    Args:
        positions: List of positions
        value_key: Key for position value

    Returns:
        Dictionary mapping ticker to weight
    """
    total_value = sum(p.get(value_key, 0) for p in positions)

    if total_value == 0:
        return {}

    weights = {}
    for position in positions:
        ticker = position.get('ticker')
        value = position.get(value_key, 0)
        weight = value / total_value
        weights[ticker] = weight

    return weights


def calculate_compound_return(
    returns: List[float]
) -> float:
    """
    Calculate compound return from series of returns.

    Args:
        returns: List of periodic returns

    Returns:
        Compound return
    """
    if not returns:
        return 0.0

    compound = 1.0
    for ret in returns:
        compound *= (1 + ret)

    return compound - 1


def calculate_arithmetic_mean_return(
    returns: List[float]
) -> float:
    """
    Calculate arithmetic mean return.

    Args:
        returns: List of returns

    Returns:
        Arithmetic mean
    """
    if not returns:
        return 0.0

    return float(np.mean(returns))


def calculate_geometric_mean_return(
    returns: List[float]
) -> float:
    """
    Calculate geometric mean return (CAGR for period returns).

    Args:
        returns: List of returns

    Returns:
        Geometric mean
    """
    if not returns:
        return 0.0

    # Compound return
    compound = calculate_compound_return(returns)

    # Geometric mean
    n = len(returns)
    geometric_mean = (1 + compound) ** (1 / n) - 1

    return float(geometric_mean)


def calculate_downside_deviation(
    returns: List[float],
    target_return: float = 0.0,
    periods_per_year: int = 252
) -> float:
    """
    Calculate downside deviation (semi-deviation).

    Args:
        returns: List of returns
        target_return: Target/minimum acceptable return
        periods_per_year: Periods per year for annualization

    Returns:
        Annualized downside deviation
    """
    if not returns:
        return 0.0

    returns_array = np.array(returns)

    # Only consider returns below target
    downside_returns = returns_array[returns_array < target_return]

    if len(downside_returns) == 0:
        return 0.0

    # Calculate squared deviations from target
    squared_deviations = (downside_returns - target_return) ** 2

    # Downside variance (using n-1 for sample)
    downside_variance = np.sum(squared_deviations) / (len(returns) - 1)

    # Annualize
    annualized_downside_dev = np.sqrt(downside_variance * periods_per_year)

    return float(annualized_downside_dev)


def calculate_calmar_ratio(
    annual_return: float,
    max_drawdown: float
) -> float:
    """
    Calculate Calmar Ratio (return / max drawdown).

    Args:
        annual_return: Annualized return
        max_drawdown: Maximum drawdown (as positive number)

    Returns:
        Calmar ratio
    """
    if max_drawdown == 0:
        return 0.0

    return annual_return / max_drawdown


def calculate_omega_ratio(
    returns: List[float],
    threshold: float = 0.0
) -> float:
    """
    Calculate Omega Ratio (probability-weighted ratio of gains to losses).

    Args:
        returns: List of returns
        threshold: Minimum acceptable return

    Returns:
        Omega ratio
    """
    if not returns:
        return 1.0

    returns_array = np.array(returns)

    gains = returns_array[returns_array > threshold] - threshold
    losses = threshold - returns_array[returns_array < threshold]

    if len(losses) == 0 or np.sum(losses) == 0:
        return float('inf')

    omega = np.sum(gains) / np.sum(losses)

    return float(omega)


def calculate_ulcer_index(
    values: List[float],
    period: int = 14
) -> float:
    """
    Calculate Ulcer Index (drawdown-based volatility measure).

    Args:
        values: List of portfolio values
        period: Lookback period

    Returns:
        Ulcer Index
    """
    if len(values) < period:
        return 0.0

    values_array = np.array(values)

    # Calculate running maximum
    running_max = np.maximum.accumulate(values_array)

    # Calculate percentage drawdown
    drawdowns = ((values_array - running_max) / running_max) * 100

    # Square the drawdowns
    squared_drawdowns = drawdowns ** 2

    # Calculate Ulcer Index (RMS of drawdowns)
    ulcer_index = np.sqrt(np.mean(squared_drawdowns[-period:]))

    return float(ulcer_index)


def calculate_kurtosis(
    returns: List[float]
) -> float:
    """
    Calculate kurtosis (tail risk measure).
    Excess kurtosis: >0 = fat tails, <0 = thin tails.

    Args:
        returns: List of returns

    Returns:
        Excess kurtosis
    """
    if len(returns) < 4:
        return 0.0

    from scipy import stats
    return float(stats.kurtosis(returns, fisher=True))  # Fisher=True gives excess kurtosis


def calculate_skewness(
    returns: List[float]
) -> float:
    """
    Calculate skewness (asymmetry of distribution).
    >0 = right skew (positive outliers), <0 = left skew (negative outliers).

    Args:
        returns: List of returns

    Returns:
        Skewness
    """
    if len(returns) < 3:
        return 0.0

    from scipy import stats
    return float(stats.skew(returns))


def time_periods_between_dates(
    start_date: datetime,
    end_date: datetime,
    frequency: str = 'daily'
) -> int:
    """
    Calculate number of periods between dates.

    Args:
        start_date: Start date
        end_date: End date
        frequency: 'daily', 'weekly', 'monthly', 'yearly'

    Returns:
        Number of periods
    """
    delta = end_date - start_date

    if frequency == 'daily':
        return delta.days
    elif frequency == 'weekly':
        return delta.days // 7
    elif frequency == 'monthly':
        return delta.days // 30
    elif frequency == 'yearly':
        return delta.days // 365
    else:
        return delta.days


def format_currency(
    amount: float,
    currency: str = 'USD',
    decimals: int = 2
) -> str:
    """
    Format amount as currency string.

    Args:
        amount: Amount to format
        currency: Currency code
        decimals: Number of decimal places

    Returns:
        Formatted currency string
    """
    currency_symbols = {
        'USD': '$',
        'EUR': '€',
        'GBP': '£',
        'CZK': 'Kč',
        'JPY': '¥'
    }

    symbol = currency_symbols.get(currency, currency + ' ')

    if currency == 'CZK':
        return f"{amount:,.{decimals}f} {symbol}"
    else:
        return f"{symbol}{amount:,.{decimals}f}"


def format_percentage(
    value: float,
    decimals: int = 2,
    include_sign: bool = False
) -> str:
    """
    Format value as percentage string.

    Args:
        value: Value to format (as decimal, e.g. 0.15 = 15%)
        decimals: Number of decimal places
        include_sign: Include + sign for positive values

    Returns:
        Formatted percentage string
    """
    percentage = value * 100

    if include_sign and percentage > 0:
        return f"+{percentage:.{decimals}f}%"
    else:
        return f"{percentage:.{decimals}f}%"
