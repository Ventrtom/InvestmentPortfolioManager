"""
Data formatting utilities.
"""

from typing import Optional
from datetime import datetime


def format_currency(amount: float, currency: str = "USD", decimals: int = 2) -> str:
    """
    Format amount as currency string.

    Args:
        amount: Amount to format
        currency: Currency code
        decimals: Number of decimal places

    Returns:
        Formatted currency string

    Examples:
        >>> format_currency(1234.56, "USD")
        "$1,234.56"
        >>> format_currency(1234.56, "EUR")
        "€1,234.56"
    """
    symbols = {
        'USD': '$',
        'EUR': '€',
        'CZK': 'Kč',
        'GBP': '£',
    }

    symbol = symbols.get(currency, currency)

    # Format with thousands separator
    formatted_amount = f"{amount:,.{decimals}f}"

    # Position symbol based on currency
    if currency == 'CZK':
        return f"{formatted_amount} {symbol}"
    else:
        return f"{symbol}{formatted_amount}"


def format_percentage(value: float, decimals: int = 2, include_sign: bool = True) -> str:
    """
    Format value as percentage.

    Args:
        value: Value to format (0.15 = 15%)
        decimals: Number of decimal places
        include_sign: Include + for positive values

    Returns:
        Formatted percentage string

    Examples:
        >>> format_percentage(0.1534)
        "+15.34%"
        >>> format_percentage(-0.05)
        "-5.00%"
    """
    pct = value * 100

    if include_sign and pct > 0:
        return f"+{pct:.{decimals}f}%"
    else:
        return f"{pct:.{decimals}f}%"


def format_number(value: float, decimals: int = 2, thousands_sep: bool = True) -> str:
    """
    Format number with optional thousands separator.

    Args:
        value: Value to format
        decimals: Number of decimal places
        thousands_sep: Include thousands separator

    Returns:
        Formatted number string

    Examples:
        >>> format_number(1234567.89)
        "1,234,567.89"
    """
    if thousands_sep:
        return f"{value:,.{decimals}f}"
    else:
        return f"{value:.{decimals}f}"


def format_date(date: datetime, format_str: str = "%Y-%m-%d") -> str:
    """
    Format datetime as string.

    Args:
        date: Datetime object
        format_str: Format string

    Returns:
        Formatted date string
    """
    return date.strftime(format_str)


def format_datetime(dt: datetime, include_time: bool = True) -> str:
    """
    Format datetime with optional time.

    Args:
        dt: Datetime object
        include_time: Include time component

    Returns:
        Formatted datetime string

    Examples:
        >>> format_datetime(datetime(2024, 1, 15, 14, 30))
        "2024-01-15 14:30"
    """
    if include_time:
        return dt.strftime("%Y-%m-%d %H:%M")
    else:
        return dt.strftime("%Y-%m-%d")


def format_shares(quantity: float, decimals: int = 4) -> str:
    """
    Format share quantity.

    Args:
        quantity: Number of shares
        decimals: Number of decimal places

    Returns:
        Formatted quantity

    Examples:
        >>> format_shares(100.5)
        "100.5000"
    """
    return f"{quantity:.{decimals}f}".rstrip('0').rstrip('.')


def format_large_number(value: float) -> str:
    """
    Format large numbers with K, M, B suffixes.

    Args:
        value: Value to format

    Returns:
        Formatted number with suffix

    Examples:
        >>> format_large_number(1500)
        "1.5K"
        >>> format_large_number(2500000)
        "2.5M"
        >>> format_large_number(1200000000)
        "1.2B"
    """
    abs_value = abs(value)

    if abs_value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.1f}B"
    elif abs_value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    elif abs_value >= 1_000:
        return f"{value / 1_000:.1f}K"
    else:
        return f"{value:.0f}"


def format_market_cap(market_cap: Optional[float]) -> str:
    """
    Format market capitalization.

    Args:
        market_cap: Market cap value

    Returns:
        Formatted market cap string
    """
    if market_cap is None:
        return "N/A"

    return format_large_number(market_cap)


def truncate_text(text: str, max_length: int = 50, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.

    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix
