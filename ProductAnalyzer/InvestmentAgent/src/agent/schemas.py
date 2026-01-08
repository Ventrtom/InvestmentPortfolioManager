"""
Pydantic schemas for structured data extraction from user input.

This module defines schemas used by the LLM to extract structured information
from natural language, particularly for transaction logging.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Literal, Optional
from datetime import date, datetime
from decimal import Decimal


class TransactionExtraction(BaseModel):
    """
    Structured transaction data extracted from user input.

    Used with LLM function calling to parse natural language like:
    - "I bought 10 shares of AAPL at $150 yesterday"
    - "Sold 5 MSFT for $420 each on January 3rd"
    - "Received dividend of $50 from VTI"
    """

    ticker: Optional[str] = Field(
        None,
        description="Stock ticker symbol (e.g., AAPL, MSFT, GOOGL)",
        examples=["AAPL", "MSFT", "VTI"]
    )

    transaction_type: Optional[Literal["BUY", "SELL", "DIVIDEND", "FEE"]] = Field(
        None,
        description="Type of transaction"
    )

    quantity: Optional[float] = Field(
        None,
        gt=0,
        description="Number of shares (must be positive)"
    )

    price: Optional[float] = Field(
        None,
        gt=0,
        description="Price per share in the specified currency (must be positive)"
    )

    currency: Optional[str] = Field(
        "USD",
        description="Currency code (ISO 4217)",
        examples=["USD", "CZK", "EUR"]
    )

    transaction_date: Optional[date] = Field(
        None,
        description="Date of the transaction (YYYY-MM-DD)"
    )

    exchange: Optional[str] = Field(
        None,
        description="Stock exchange (e.g., NASDAQ, NYSE, XETRA)",
        examples=["NASDAQ", "NYSE", "XETRA"]
    )

    notes: Optional[str] = Field(
        None,
        description="Additional notes or comments about the transaction"
    )

    # Metadata fields for extraction quality
    is_complete: bool = Field(
        False,
        description="True if all required fields (ticker, type, quantity, price, date) are present"
    )

    missing_fields: list[str] = Field(
        default_factory=list,
        description="List of required field names that are still missing"
    )

    confidence: float = Field(
        0.0,
        ge=0.0,
        le=1.0,
        description="Confidence score of the extraction (0.0 to 1.0)"
    )

    @field_validator('ticker')
    @classmethod
    def ticker_uppercase(cls, v: Optional[str]) -> Optional[str]:
        """Convert ticker to uppercase"""
        return v.upper() if v else None

    @field_validator('currency')
    @classmethod
    def currency_uppercase(cls, v: Optional[str]) -> Optional[str]:
        """Convert currency to uppercase"""
        return v.upper() if v else None

    def get_missing_required_fields(self) -> list[str]:
        """
        Get list of missing required fields for a complete transaction.

        Required fields:
        - ticker
        - transaction_type
        - quantity
        - price
        - transaction_date

        Returns:
            List of field names that are None or invalid
        """
        missing = []

        if not self.ticker:
            missing.append("ticker")
        if not self.transaction_type:
            missing.append("transaction_type")
        if self.quantity is None or self.quantity <= 0:
            missing.append("quantity")
        if self.price is None or self.price <= 0:
            missing.append("price")
        if not self.transaction_date:
            missing.append("transaction_date")

        return missing

    def update_completeness(self) -> None:
        """Update is_complete and missing_fields based on current values"""
        self.missing_fields = self.get_missing_required_fields()
        self.is_complete = len(self.missing_fields) == 0

    def merge(self, other: "TransactionExtraction") -> "TransactionExtraction":
        """
        Merge this extraction with another, preferring non-None values from other.

        This is useful for multi-turn conversations where we accumulate information
        across multiple user messages.

        Args:
            other: Another TransactionExtraction to merge with

        Returns:
            New TransactionExtraction with merged data
        """
        merged = TransactionExtraction(
            ticker=other.ticker if other.ticker else self.ticker,
            transaction_type=other.transaction_type if other.transaction_type else self.transaction_type,
            quantity=other.quantity if other.quantity is not None else self.quantity,
            price=other.price if other.price is not None else self.price,
            currency=other.currency if other.currency != "USD" else self.currency,  # Prefer non-default
            transaction_date=other.transaction_date if other.transaction_date else self.transaction_date,
            exchange=other.exchange if other.exchange else self.exchange,
            notes=f"{self.notes or ''} {other.notes or ''}".strip() if (self.notes or other.notes) else None,
            confidence=max(self.confidence, other.confidence)
        )

        merged.update_completeness()
        return merged

    def to_transaction_dict(self) -> dict:
        """
        Convert to dictionary format suitable for TransactionService.

        Returns:
            Dictionary with transaction data ready for database insertion
        """
        if not self.is_complete:
            raise ValueError(f"Transaction is incomplete. Missing fields: {', '.join(self.missing_fields)}")

        return {
            "ticker": self.ticker,
            "transaction_type": self.transaction_type,
            "quantity": self.quantity,
            "price": self.price,
            "currency": self.currency,
            "transaction_date": self.transaction_date,
            "exchange": self.exchange,
            "notes": self.notes
        }

    def to_display_dict(self) -> dict:
        """
        Convert to dictionary format suitable for display to user.

        Returns:
            Dictionary with formatted strings for display
        """
        return {
            "Ticker": self.ticker or "Not specified",
            "Type": self.transaction_type or "Not specified",
            "Quantity": f"{self.quantity:.0f} shares" if self.quantity else "Not specified",
            "Price": f"${self.price:.2f}" if self.price else "Not specified",
            "Currency": self.currency or "USD",
            "Date": self.transaction_date.strftime("%Y-%m-%d") if self.transaction_date else "Not specified",
            "Exchange": self.exchange or "Auto-detect",
            "Notes": self.notes or "None"
        }


class TransactionConfirmation(BaseModel):
    """
    User confirmation response for a proposed transaction.

    Used to parse user's yes/no response to transaction confirmation.
    """

    confirmed: bool = Field(
        description="True if user confirms the transaction, False if they reject it"
    )

    modifications: Optional[str] = Field(
        None,
        description="Any modifications the user wants to make to the transaction"
    )
