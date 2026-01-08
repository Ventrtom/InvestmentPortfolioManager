"""
Tests for transaction extraction schema and functionality.
"""

import pytest
from datetime import date
from src.agent.schemas import TransactionExtraction, TransactionConfirmation


class TestTransactionExtraction:
    """Test TransactionExtraction schema"""

    def test_empty_extraction(self):
        """Test creating an empty extraction"""
        extraction = TransactionExtraction()
        assert extraction.ticker is None
        assert extraction.transaction_type is None
        assert extraction.is_complete is False
        assert extraction.confidence == 0.0

    def test_complete_extraction(self):
        """Test a complete transaction extraction"""
        extraction = TransactionExtraction(
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.50,
            transaction_date=date(2026, 1, 5),
            currency="USD"
        )

        extraction.update_completeness()

        assert extraction.ticker == "AAPL"
        assert extraction.transaction_type == "BUY"
        assert extraction.quantity == 10.0
        assert extraction.price == 150.50
        assert extraction.is_complete is True
        assert len(extraction.missing_fields) == 0

    def test_partial_extraction(self):
        """Test a partial extraction with missing fields"""
        extraction = TransactionExtraction(
            ticker="MSFT",
            quantity=5.0
        )

        extraction.update_completeness()

        assert extraction.is_complete is False
        assert "transaction_type" in extraction.missing_fields
        assert "price" in extraction.missing_fields
        assert "transaction_date" in extraction.missing_fields

    def test_ticker_uppercase_validation(self):
        """Test that ticker is converted to uppercase"""
        extraction = TransactionExtraction(ticker="aapl")
        assert extraction.ticker == "AAPL"

    def test_currency_uppercase_validation(self):
        """Test that currency is converted to uppercase"""
        extraction = TransactionExtraction(currency="czk")
        assert extraction.currency == "CZK"

    def test_get_missing_required_fields(self):
        """Test missing fields detection"""
        extraction = TransactionExtraction(
            ticker="AAPL",
            quantity=10.0
        )

        missing = extraction.get_missing_required_fields()

        assert "ticker" not in missing
        assert "quantity" not in missing
        assert "transaction_type" in missing
        assert "price" in missing
        assert "transaction_date" in missing

    def test_merge_extractions(self):
        """Test merging two extractions"""
        extraction1 = TransactionExtraction(
            ticker="AAPL",
            quantity=10.0,
            confidence=0.8
        )

        extraction2 = TransactionExtraction(
            transaction_type="BUY",
            price=150.0,
            transaction_date=date(2026, 1, 5),
            confidence=0.9
        )

        merged = extraction1.merge(extraction2)

        assert merged.ticker == "AAPL"
        assert merged.quantity == 10.0
        assert merged.transaction_type == "BUY"
        assert merged.price == 150.0
        assert merged.transaction_date == date(2026, 1, 5)
        assert merged.confidence == 0.9  # Max confidence

    def test_merge_prefers_new_values(self):
        """Test that merge prefers non-None values from newer extraction"""
        extraction1 = TransactionExtraction(
            ticker="AAPL",
            quantity=10.0
        )

        extraction2 = TransactionExtraction(
            ticker="MSFT",  # Should override
            quantity=5.0    # Should override
        )

        merged = extraction1.merge(extraction2)

        assert merged.ticker == "MSFT"
        assert merged.quantity == 5.0

    def test_merge_notes(self):
        """Test merging notes from multiple extractions"""
        extraction1 = TransactionExtraction(notes="First note")
        extraction2 = TransactionExtraction(notes="Second note")

        merged = extraction1.merge(extraction2)

        assert "First note" in merged.notes
        assert "Second note" in merged.notes

    def test_to_transaction_dict_complete(self):
        """Test converting complete extraction to transaction dict"""
        extraction = TransactionExtraction(
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.0,
            transaction_date=date(2026, 1, 5),
            currency="USD",
            exchange="NASDAQ",
            notes="Test transaction"
        )

        extraction.update_completeness()
        txn_dict = extraction.to_transaction_dict()

        assert txn_dict["ticker"] == "AAPL"
        assert txn_dict["transaction_type"] == "BUY"
        assert txn_dict["quantity"] == 10.0
        assert txn_dict["price"] == 150.0
        assert txn_dict["transaction_date"] == date(2026, 1, 5)
        assert txn_dict["currency"] == "USD"
        assert txn_dict["exchange"] == "NASDAQ"
        assert txn_dict["notes"] == "Test transaction"

    def test_to_transaction_dict_incomplete_raises(self):
        """Test that incomplete extraction cannot be converted"""
        extraction = TransactionExtraction(
            ticker="AAPL",
            quantity=10.0
        )

        extraction.update_completeness()

        with pytest.raises(ValueError, match="incomplete"):
            extraction.to_transaction_dict()

    def test_to_display_dict(self):
        """Test converting to display format"""
        extraction = TransactionExtraction(
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10.0,
            price=150.50,
            transaction_date=date(2026, 1, 5)
        )

        display = extraction.to_display_dict()

        assert display["Ticker"] == "AAPL"
        assert display["Type"] == "BUY"
        assert display["Quantity"] == "10 shares"
        assert display["Price"] == "$150.50"
        assert display["Date"] == "2026-01-05"

    def test_to_display_dict_partial(self):
        """Test display dict with missing fields"""
        extraction = TransactionExtraction(ticker="AAPL")

        display = extraction.to_display_dict()

        assert display["Ticker"] == "AAPL"
        assert display["Type"] == "Not specified"
        assert display["Quantity"] == "Not specified"


class TestTransactionConfirmation:
    """Test TransactionConfirmation schema"""

    def test_confirmed_true(self):
        """Test confirmed response"""
        confirmation = TransactionConfirmation(confirmed=True)
        assert confirmation.confirmed is True
        assert confirmation.modifications is None

    def test_confirmed_with_modifications(self):
        """Test confirmed with modifications"""
        confirmation = TransactionConfirmation(
            confirmed=False,
            modifications="Change price to $155"
        )
        assert confirmation.confirmed is False
        assert "Change price to $155" in confirmation.modifications


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
