"""
Custom exceptions for the Investment Agent.
"""


class InvestmentAgentException(Exception):
    """Base exception for all Investment Agent errors."""
    pass


class ConfigurationError(InvestmentAgentException):
    """Raised when configuration is invalid or missing."""
    pass


class DatabaseError(InvestmentAgentException):
    """Raised when database operations fail."""
    pass


class TransactionError(InvestmentAgentException):
    """Raised when transaction operations fail."""
    pass


class InvalidTransactionError(TransactionError):
    """Raised when transaction data is invalid."""
    pass


class DuplicateTransactionError(TransactionError):
    """Raised when attempting to create duplicate transaction."""
    pass


class MarketDataError(InvestmentAgentException):
    """Raised when market data fetching fails."""
    pass


class APIError(InvestmentAgentException):
    """Raised when external API calls fail."""
    pass


class AlphaVantageError(APIError):
    """Raised when Alpha Vantage API fails."""
    pass


class YahooFinanceError(APIError):
    """Raised when Yahoo Finance API fails."""
    pass


class GoogleSheetsError(APIError):
    """Raised when Google Sheets API fails."""
    pass


class AnalysisError(InvestmentAgentException):
    """Raised when portfolio analysis fails."""
    pass


class InsufficientDataError(AnalysisError):
    """Raised when there's not enough data for analysis."""
    pass


class ReportGenerationError(InvestmentAgentException):
    """Raised when report generation fails."""
    pass


class VisualizationError(InvestmentAgentException):
    """Raised when chart generation fails."""
    pass


class CurrencyConversionError(InvestmentAgentException):
    """Raised when currency conversion fails."""
    pass


class ValidationError(InvestmentAgentException):
    """Raised when data validation fails."""
    pass


class PortfolioError(InvestmentAgentException):
    """Raised when portfolio operations fail."""
    pass
