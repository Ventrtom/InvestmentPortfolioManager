"""
Unit tests for validation utilities.
Tests all validation functions with valid and invalid inputs.
"""

import pytest
from datetime import datetime

from src.utils.validators import (
    validate_ticker,
    validate_transaction_type,
    validate_quantity,
    validate_price,
    validate_currency,
    validate_date,
    validate_exchange
)
from src.utils.exceptions import ValidationError


@pytest.mark.unit
class TestValidateTicker:
    """Test ticker validation."""

    def test_validate_ticker_valid_basic(self):
        """Test validation of basic ticker symbols."""
        assert validate_ticker('AAPL') == 'AAPL'
        assert validate_ticker('msft') == 'MSFT'  # Uppercase conversion
        assert validate_ticker('  googl  ') == 'GOOGL'  # Strip whitespace

    def test_validate_ticker_valid_with_numbers(self):
        """Test validation of tickers with numbers."""
        assert validate_ticker('BRK.B') == 'BRK.B'
        assert validate_ticker('GOOG') == 'GOOG'

    def test_validate_ticker_valid_with_dot(self):
        """Test validation of tickers with dots (for exchange notation)."""
        assert validate_ticker('BRK.A') == 'BRK.A'
        assert validate_ticker('BRK.B') == 'BRK.B'

    def test_validate_ticker_empty(self):
        """Test validation fails for empty ticker."""
        with pytest.raises(ValidationError, match="Ticker cannot be empty"):
            validate_ticker('')

    def test_validate_ticker_too_long(self):
        """Test validation fails for too long ticker."""
        with pytest.raises(ValidationError, match="Invalid ticker format"):
            validate_ticker('VERYLONGTICKER')  # More than 10 chars

    def test_validate_ticker_invalid_characters(self):
        """Test validation fails for invalid characters."""
        with pytest.raises(ValidationError, match="Invalid ticker format"):
            validate_ticker('AAP@L')

        with pytest.raises(ValidationError, match="Invalid ticker format"):
            validate_ticker('AAP L')  # Space

        with pytest.raises(ValidationError, match="Invalid ticker format"):
            validate_ticker('AAP-L')  # Hyphen


@pytest.mark.unit
class TestValidateTransactionType:
    """Test transaction type validation."""

    def test_validate_transaction_type_valid(self):
        """Test validation of valid transaction types."""
        assert validate_transaction_type('BUY') == 'BUY'
        assert validate_transaction_type('buy') == 'BUY'  # Uppercase conversion
        assert validate_transaction_type('  SELL  ') == 'SELL'  # Strip whitespace
        assert validate_transaction_type('DIVIDEND') == 'DIVIDEND'
        assert validate_transaction_type('FEE') == 'FEE'

    def test_validate_transaction_type_invalid(self):
        """Test validation fails for invalid types."""
        with pytest.raises(ValidationError, match="Invalid transaction type: TRANSFER"):
            validate_transaction_type('TRANSFER')

        with pytest.raises(ValidationError, match="Must be one of"):
            validate_transaction_type('INVALID')


@pytest.mark.unit
class TestValidateQuantity:
    """Test quantity validation."""

    def test_validate_quantity_valid(self):
        """Test validation of valid quantities."""
        assert validate_quantity(10.0) == 10.0
        assert validate_quantity(0.5) == 0.5  # Fractional shares
        assert validate_quantity(100) == 100
        assert validate_quantity(0.001) == 0.001  # Very small quantity

    def test_validate_quantity_zero(self):
        """Test validation fails for zero quantity."""
        with pytest.raises(ValidationError, match="Quantity must be positive"):
            validate_quantity(0.0)

    def test_validate_quantity_negative(self):
        """Test validation fails for negative quantity."""
        with pytest.raises(ValidationError, match="Quantity must be positive"):
            validate_quantity(-10.0)


@pytest.mark.unit
class TestValidatePrice:
    """Test price validation."""

    def test_validate_price_valid(self):
        """Test validation of valid prices."""
        assert validate_price(150.50) == 150.50
        assert validate_price(1.00) == 1.00
        assert validate_price(0.01) == 0.01  # Penny stocks
        assert validate_price(10000.00) == 10000.00

    def test_validate_price_zero(self):
        """Test validation fails for zero price."""
        with pytest.raises(ValidationError, match="Price must be positive"):
            validate_price(0.0)

    def test_validate_price_negative(self):
        """Test validation fails for negative price."""
        with pytest.raises(ValidationError, match="Price must be positive"):
            validate_price(-150.50)


@pytest.mark.unit
class TestValidateCurrency:
    """Test currency validation."""

    def test_validate_currency_valid(self):
        """Test validation of valid currencies."""
        assert validate_currency('USD') == 'USD'
        assert validate_currency('usd') == 'USD'  # Uppercase conversion
        assert validate_currency('  EUR  ') == 'EUR'  # Strip whitespace
        assert validate_currency('GBP') == 'GBP'
        assert validate_currency('CZK') == 'CZK'

    def test_validate_currency_invalid(self):
        """Test validation fails for invalid currencies."""
        with pytest.raises(ValidationError, match="Invalid currency: JPY"):
            validate_currency('JPY')

        with pytest.raises(ValidationError, match="Must be one of"):
            validate_currency('XYZ')


@pytest.mark.unit
class TestValidateDate:
    """Test date validation."""

    def test_validate_date_yyyy_mm_dd(self):
        """Test validation of YYYY-MM-DD format."""
        result = validate_date('2024-01-15')
        assert isinstance(result, datetime)
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_validate_date_dd_mm_yyyy(self):
        """Test validation of DD/MM/YYYY format."""
        result = validate_date('15/01/2024')
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_validate_date_mm_dd_yyyy(self):
        """Test validation of MM/DD/YYYY format."""
        result = validate_date('01/15/2024')
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_validate_date_with_time(self):
        """Test validation of date with time."""
        result = validate_date('2024-01-15 10:30:00')
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15
        assert result.hour == 10
        assert result.minute == 30

    def test_validate_date_dd_dot_mm_dot_yyyy(self):
        """Test validation of DD.MM.YYYY format."""
        result = validate_date('15.01.2024')
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_validate_date_empty(self):
        """Test validation fails for empty date."""
        with pytest.raises(ValidationError, match="Date cannot be empty"):
            validate_date('')

    def test_validate_date_invalid_format(self):
        """Test validation fails for invalid date format."""
        with pytest.raises(ValidationError, match="Invalid date format"):
            validate_date('2024/01/15')  # Not a supported format

        with pytest.raises(ValidationError, match="Expected format"):
            validate_date('Jan 15, 2024')

    def test_validate_date_invalid_date(self):
        """Test validation fails for invalid dates."""
        with pytest.raises(ValidationError, match="Invalid date format"):
            validate_date('2024-13-01')  # Month 13

        with pytest.raises(ValidationError, match="Invalid date format"):
            validate_date('2024-02-30')  # Feb 30


@pytest.mark.unit
class TestValidateExchange:
    """Test exchange validation."""

    def test_validate_exchange_valid(self):
        """Test validation of valid exchanges."""
        assert validate_exchange('NYSE') == 'NYSE'
        assert validate_exchange('nasdaq') == 'NASDAQ'  # Uppercase conversion
        assert validate_exchange('  LSE  ') == 'LSE'  # Strip whitespace
        assert validate_exchange('PSE') == 'PSE'
        assert validate_exchange('EURONEXT') == 'EURONEXT'

    def test_validate_exchange_none(self):
        """Test validation allows None."""
        assert validate_exchange(None) is None
        assert validate_exchange('') is None

    def test_validate_exchange_unknown_allowed(self):
        """Test validation allows unknown exchanges (with warning)."""
        # Unknown exchanges are allowed but not validated
        result = validate_exchange('UNKNOWN')
        assert result == 'UNKNOWN'  # Still returns the exchange


@pytest.mark.unit
class TestValidationEdgeCases:
    """Test edge cases and combinations."""

    def test_ticker_whitespace_handling(self):
        """Test ticker handles various whitespace."""
        assert validate_ticker('  AAPL  ') == 'AAPL'
        assert validate_ticker('\tMSFT\n') == 'MSFT'

    def test_currency_case_insensitive(self):
        """Test currency is case insensitive."""
        assert validate_currency('usd') == 'USD'
        assert validate_currency('Usd') == 'USD'
        assert validate_currency('USD') == 'USD'

    def test_transaction_type_case_insensitive(self):
        """Test transaction type is case insensitive."""
        assert validate_transaction_type('buy') == 'BUY'
        assert validate_transaction_type('Buy') == 'BUY'
        assert validate_transaction_type('BUY') == 'BUY'

    def test_quantity_float_precision(self):
        """Test quantity preserves float precision."""
        assert validate_quantity(10.123456) == 10.123456
        assert validate_quantity(0.0001) == 0.0001

    def test_price_float_precision(self):
        """Test price preserves float precision."""
        assert validate_price(150.123456) == 150.123456
        assert validate_price(0.0001) == 0.0001
