"""
Input validation utilities.
"""

import re
from datetime import datetime
from typing import Optional
from .exceptions import ValidationError


def validate_ticker(ticker: str) -> str:
    """
    Validate ticker symbol format.

    Args:
        ticker: Ticker symbol

    Returns:
        Uppercase ticker

    Raises:
        ValidationError: If ticker format is invalid
    """
    if not ticker:
        raise ValidationError("Ticker cannot be empty")

    ticker = ticker.upper().strip()

    # Basic ticker validation (1-10 alphanumeric characters, possibly with dot for exchanges)
    if not re.match(r'^[A-Z0-9.]{1,10}$', ticker):
        raise ValidationError(f"Invalid ticker format: {ticker}")

    return ticker


def validate_transaction_type(transaction_type: str) -> str:
    """
    Validate transaction type.

    Args:
        transaction_type: Type of transaction

    Returns:
        Uppercase transaction type

    Raises:
        ValidationError: If type is invalid
    """
    valid_types = {'BUY', 'SELL', 'DIVIDEND', 'FEE'}
    transaction_type = transaction_type.upper().strip()

    if transaction_type not in valid_types:
        raise ValidationError(
            f"Invalid transaction type: {transaction_type}. "
            f"Must be one of: {', '.join(valid_types)}"
        )

    return transaction_type


def validate_quantity(quantity: float) -> float:
    """
    Validate quantity.

    Args:
        quantity: Number of shares

    Returns:
        Validated quantity

    Raises:
        ValidationError: If quantity is invalid
    """
    if quantity <= 0:
        raise ValidationError("Quantity must be positive")

    return quantity


def validate_price(price: float) -> float:
    """
    Validate price.

    Args:
        price: Price per share

    Returns:
        Validated price

    Raises:
        ValidationError: If price is invalid
    """
    if price <= 0:
        raise ValidationError("Price must be positive")

    return price


def validate_currency(currency: str) -> str:
    """
    Validate currency code.

    Args:
        currency: Currency code

    Returns:
        Uppercase currency code

    Raises:
        ValidationError: If currency is invalid
    """
    valid_currencies = {'USD', 'EUR', 'CZK', 'GBP'}
    currency = currency.upper().strip()

    if currency not in valid_currencies:
        raise ValidationError(
            f"Invalid currency: {currency}. "
            f"Must be one of: {', '.join(valid_currencies)}"
        )

    return currency


def validate_date(date_str: str) -> datetime:
    """
    Validate and parse date string.

    Args:
        date_str: Date string in various formats (or datetime/date object)

    Returns:
        Parsed datetime object

    Raises:
        ValidationError: If date format is invalid
    """
    # If already a datetime object, return it
    if isinstance(date_str, datetime):
        return date_str

    # If it's a date object (not datetime), convert to datetime
    from datetime import date
    if isinstance(date_str, date):
        return datetime.combine(date_str, datetime.min.time())

    if not date_str:
        raise ValidationError("Date cannot be empty")

    # Try various date formats
    formats = [
        '%Y-%m-%d',
        '%d/%m/%Y',
        '%m/%d/%Y',
        '%Y-%m-%d %H:%M:%S',
        '%d.%m.%Y',
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue

    raise ValidationError(
        f"Invalid date format: {date_str}. "
        f"Expected format: YYYY-MM-DD or DD/MM/YYYY"
    )


def validate_exchange(exchange: Optional[str]) -> Optional[str]:
    """
    Validate exchange code.

    Args:
        exchange: Exchange code

    Returns:
        Uppercase exchange code or None

    Raises:
        ValidationError: If exchange is invalid
    """
    if not exchange:
        return None

    valid_exchanges = {
        'NYSE', 'NASDAQ', 'PSE', 'LSE', 'EURONEXT',
        'XETRA', 'TSX', 'ASX', 'HKEX', 'SGX'
    }
    exchange = exchange.upper().strip()

    if exchange not in valid_exchanges:
        # Warning but allow unknown exchanges
        pass

    return exchange
