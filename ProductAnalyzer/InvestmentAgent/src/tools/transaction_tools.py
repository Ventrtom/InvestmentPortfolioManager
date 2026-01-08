"""
Transaction Tools - LangChain tools for transaction management.
These tools allow the agent to interact with the transaction service.
"""

from typing import Optional, List, Dict, Any
from langchain_core.tools import tool
from loguru import logger

from ..services.transaction_service import TransactionService
from ..data.database import Database
from ..utils.exceptions import ValidationError, TransactionError


# Initialize service (singleton pattern)
_db = Database()
_transaction_service = TransactionService(_db)


@tool
def add_transaction_tool(
    ticker: str,
    transaction_type: str,
    quantity: float,
    price: float,
    transaction_date: str,
    currency: str = "USD",
    exchange: Optional[str] = None,
    fees: float = 0.0,
    notes: Optional[str] = None
) -> str:
    """
    Add a new transaction (BUY, SELL, DIVIDEND, or FEE) to the portfolio.

    Args:
        ticker: Stock ticker symbol (e.g., 'AAPL', 'MSFT')
        transaction_type: Type of transaction - must be one of: BUY, SELL, DIVIDEND, FEE
        quantity: Number of shares (positive number)
        price: Price per share in the specified currency
        transaction_date: Date of transaction in YYYY-MM-DD format (e.g., '2024-01-15')
        currency: Currency code (default: USD). Supported: USD, EUR, GBP, CZK
        exchange: Stock exchange code (optional, e.g., 'NASDAQ', 'NYSE')
        fees: Transaction fees in the same currency (default: 0.0)
        notes: Optional notes about the transaction

    Returns:
        Success message with transaction ID or error message

    Examples:
        - Buy: add_transaction_tool('AAPL', 'BUY', 10, 150.00, '2024-01-15')
        - Sell: add_transaction_tool('MSFT', 'SELL', 5, 380.00, '2024-02-01', fees=9.99)
        - Dividend: add_transaction_tool('VTI', 'DIVIDEND', 1, 2.50, '2024-03-01')
    """
    try:
        logger.info(f"Tool: Adding transaction {transaction_type} {quantity} {ticker}")

        transaction = _transaction_service.add_transaction(
            ticker=ticker.upper(),
            transaction_type=transaction_type.upper(),
            quantity=quantity,
            price=price,
            transaction_date=transaction_date,
            currency=currency.upper(),
            exchange=exchange.upper() if exchange else None,
            fees=fees,
            notes=notes
        )

        return f" Transaction added successfully! ID: {transaction['id']}, {transaction_type} {quantity} shares of {ticker} at {currency} {price:.2f}"

    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        return f" Validation error: {str(e)}"
    except TransactionError as e:
        logger.error(f"Transaction error: {e}")
        return f" Transaction error: {str(e)}"
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return f" Error adding transaction: {str(e)}"


@tool
def list_transactions_tool(
    ticker: Optional[str] = None,
    transaction_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 50
) -> str:
    """
    List transactions with optional filters.

    Args:
        ticker: Filter by ticker symbol (optional)
        transaction_type: Filter by type - BUY, SELL, DIVIDEND, FEE (optional)
        start_date: Filter by start date in YYYY-MM-DD format (optional)
        end_date: Filter by end date in YYYY-MM-DD format (optional)
        limit: Maximum number of transactions to return (default: 50)

    Returns:
        Formatted list of transactions or error message

    Examples:
        - All: list_transactions_tool()
        - By ticker: list_transactions_tool(ticker='AAPL')
        - By type: list_transactions_tool(transaction_type='BUY')
        - Date range: list_transactions_tool(start_date='2024-01-01', end_date='2024-12-31')
    """
    try:
        logger.info(f"Tool: Listing transactions (ticker={ticker}, type={transaction_type}, limit={limit})")

        transactions = _transaction_service.get_transactions(
            ticker=ticker.upper() if ticker else None,
            transaction_type=transaction_type.upper() if transaction_type else None,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )

        if not transactions:
            return "No transactions found matching the criteria."

        # Format output
        result = f"Found {len(transactions)} transaction(s):\n\n"
        for txn in transactions:
            result += f"ID {txn['id']}: {txn['transaction_date']} - {txn['transaction_type']} {txn['quantity']} {txn['ticker']} @ {txn['currency']} {txn['price']:.2f}"
            if txn['fees'] > 0:
                result += f" (fees: {txn['currency']} {txn['fees']:.2f})"
            if txn['notes']:
                result += f" - {txn['notes']}"
            result += "\n"

        return result

    except Exception as e:
        logger.error(f"Error listing transactions: {e}")
        return f" Error listing transactions: {str(e)}"


@tool
def get_transaction_by_id_tool(transaction_id: int) -> str:
    """
    Get detailed information about a specific transaction by its ID.

    Args:
        transaction_id: The unique ID of the transaction

    Returns:
        Detailed transaction information or error message
    """
    try:
        logger.info(f"Tool: Getting transaction ID {transaction_id}")

        transaction = _transaction_service.get_transaction_by_id(transaction_id)

        if not transaction:
            return f" Transaction with ID {transaction_id} not found."

        # Format detailed output
        result = f"Transaction ID: {transaction['id']}\n"
        result += f"Ticker: {transaction['ticker']}\n"
        result += f"Type: {transaction['transaction_type']}\n"
        result += f"Quantity: {transaction['quantity']}\n"
        result += f"Price: {transaction['currency']} {transaction['price']:.2f}\n"
        result += f"Total: {transaction['currency']} {transaction['quantity'] * transaction['price']:.2f}\n"
        result += f"Date: {transaction['transaction_date']}\n"
        if transaction['exchange']:
            result += f"Exchange: {transaction['exchange']}\n"
        if transaction['fees'] > 0:
            result += f"Fees: {transaction['currency']} {transaction['fees']:.2f}\n"
        if transaction['notes']:
            result += f"Notes: {transaction['notes']}\n"
        result += f"Source: {transaction['source']}\n"
        result += f"Created: {transaction['created_at']}\n"

        return result

    except Exception as e:
        logger.error(f"Error getting transaction: {e}")
        return f" Error getting transaction: {str(e)}"


@tool
def update_transaction_tool(
    transaction_id: int,
    quantity: Optional[float] = None,
    price: Optional[float] = None,
    notes: Optional[str] = None
) -> str:
    """
    Update an existing transaction. Only specified fields will be updated.

    Args:
        transaction_id: The unique ID of the transaction to update
        quantity: New quantity (optional)
        price: New price (optional)
        notes: New notes (optional)

    Returns:
        Success message or error message

    Example:
        - Update price: update_transaction_tool(5, price=155.50)
        - Update notes: update_transaction_tool(5, notes="Corrected price")
    """
    try:
        logger.info(f"Tool: Updating transaction ID {transaction_id}")

        # Build updates dict
        updates = {}
        if quantity is not None:
            updates['quantity'] = quantity
        if price is not None:
            updates['price'] = price
        if notes is not None:
            updates['notes'] = notes

        if not updates:
            return " No fields specified for update."

        transaction = _transaction_service.update_transaction(transaction_id, **updates)

        return f" Transaction {transaction_id} updated successfully!"

    except TransactionError as e:
        logger.error(f"Transaction error: {e}")
        return f" Transaction error: {str(e)}"
    except Exception as e:
        logger.error(f"Error updating transaction: {e}")
        return f" Error updating transaction: {str(e)}"


@tool
def delete_transaction_tool(transaction_id: int) -> str:
    """
    Delete a transaction by its ID. This will also recalculate positions.

    Args:
        transaction_id: The unique ID of the transaction to delete

    Returns:
        Success message or error message

    WARNING: This action cannot be undone!
    """
    try:
        logger.info(f"Tool: Deleting transaction ID {transaction_id}")

        success = _transaction_service.delete_transaction(transaction_id)

        if success:
            return f" Transaction {transaction_id} deleted successfully. Positions recalculated."
        else:
            return f" Failed to delete transaction {transaction_id}."

    except TransactionError as e:
        logger.error(f"Transaction error: {e}")
        return f" Transaction error: {str(e)}"
    except Exception as e:
        logger.error(f"Error deleting transaction: {e}")
        return f" Error deleting transaction: {str(e)}"


@tool
def get_transaction_summary_tool() -> str:
    """
    Get summary statistics about all transactions.

    Returns:
        Summary of total transactions, buys, sells, dividends, and net invested amount
    """
    try:
        logger.info("Tool: Getting transaction summary")

        summary = _transaction_service.get_transaction_summary()

        result = "📊 Transaction Summary:\n\n"
        result += f"Total Transactions: {summary['total_transactions']}\n"
        result += f"Buy Transactions: {summary['total_buys']}\n"
        result += f"Sell Transactions: {summary['total_sells']}\n"
        result += f"Dividend Transactions: {summary['total_dividends']}\n"
        result += f"\nTotal Invested: ${summary['total_invested']:.2f}\n"
        result += f"Total Divested: ${summary['total_divested']:.2f}\n"
        result += f"Net Invested: ${summary['net_invested']:.2f}\n"

        return result

    except Exception as e:
        logger.error(f"Error getting transaction summary: {e}")
        return f" Error getting transaction summary: {str(e)}"


# Export all tools as a list for easy registration
TRANSACTION_TOOLS = [
    add_transaction_tool,
    list_transactions_tool,
    get_transaction_by_id_tool,
    update_transaction_tool,
    delete_transaction_tool,
    get_transaction_summary_tool
]
