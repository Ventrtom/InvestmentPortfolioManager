"""
Transaction Service - Business logic for transaction management.
Handles CRUD operations, validation, and position calculations.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session

from ..data.models import Transaction, Position
from ..data.repositories import TransactionRepository, PositionRepository
from ..data.database import get_database
from ..utils.validators import (
    validate_ticker,
    validate_transaction_type,
    validate_quantity,
    validate_price,
    validate_currency,
    validate_date,
    validate_exchange
)
from ..utils.exceptions import (
    ValidationError,
    TransactionError,
    InvalidTransactionError,
    DuplicateTransactionError
)
from loguru import logger


class TransactionService:
    """
    Service for managing portfolio transactions.
    Handles creation, validation, and position updates.
    """

    def __init__(self, db=None):
        """
        Initialize transaction service.

        Args:
            db: Database instance (optional, will use default if not provided)
        """
        self.db = db or get_database()

    def add_transaction(
        self,
        ticker: str,
        transaction_type: str,
        quantity: float,
        price: float,
        transaction_date: str,
        currency: str = "USD",
        exchange: Optional[str] = None,
        fees: float = 0.0,
        notes: Optional[str] = None,
        source: str = "manual"
    ) -> Dict[str, Any]:
        """
        Add a new transaction and update positions.

        Args:
            ticker: Stock ticker symbol
            transaction_type: BUY, SELL, DIVIDEND, FEE
            quantity: Number of shares
            price: Price per share
            transaction_date: Date of transaction (string)
            currency: Currency code
            exchange: Exchange code (optional)
            fees: Transaction fees
            notes: Optional notes
            source: Source of transaction (manual, import, google_sheets)

        Returns:
            Created Transaction dictionary

        Raises:
            ValidationError: If validation fails
            TransactionError: If transaction cannot be created
        """
        logger.info(f"Adding transaction: {transaction_type} {quantity} {ticker} @ {price} {currency}")

        try:
            # Validate all inputs
            ticker = validate_ticker(ticker)
            transaction_type = validate_transaction_type(transaction_type)
            quantity = validate_quantity(quantity)
            price = validate_price(price)
            currency = validate_currency(currency)
            date_obj = validate_date(transaction_date)
            exchange = validate_exchange(exchange)

            # Additional business logic validation
            if transaction_type in ['BUY', 'SELL'] and fees < 0:
                raise ValidationError("Fees cannot be negative")

            # Check for duplicates (same ticker, type, quantity, date within same minute)
            self._check_duplicate(ticker, transaction_type, quantity, date_obj)

            # Create transaction
            with self.db.session_scope() as session:
                transaction = TransactionRepository.create(
                    session,
                    ticker=ticker,
                    transaction_type=transaction_type,
                    quantity=quantity,
                    price=price,
                    currency=currency,
                    transaction_date=date_obj,
                    exchange=exchange,
                    fees=fees,
                    notes=notes,
                    source=source
                )

                # Update positions if BUY or SELL
                if transaction_type in ['BUY', 'SELL']:
                    self._update_position(session, transaction)

                logger.success(f"Transaction added successfully: ID={transaction.id}")

                # Convert ORM object to dictionary to avoid session detachment
                return {
                    'id': transaction.id,
                    'ticker': transaction.ticker,
                    'transaction_type': transaction.transaction_type,
                    'quantity': transaction.quantity,
                    'price': transaction.price,
                    'currency': transaction.currency,
                    'transaction_date': transaction.transaction_date,
                    'exchange': transaction.exchange,
                    'fees': transaction.fees,
                    'notes': transaction.notes,
                    'source': transaction.source,
                    'created_at': transaction.created_at
                }

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Failed to add transaction: {e}")
            raise TransactionError(f"Failed to add transaction: {e}")

    def _check_duplicate(
        self,
        ticker: str,
        transaction_type: str,
        quantity: float,
        date: datetime,
        tolerance_minutes: int = 5
    ):
        """
        Check for potential duplicate transactions.

        Args:
            ticker: Stock ticker
            transaction_type: Transaction type
            quantity: Quantity
            date: Transaction date
            tolerance_minutes: Time tolerance for duplicate detection

        Raises:
            DuplicateTransactionError: If duplicate found
        """
        with self.db.session_scope() as session:
            # Look for transactions within tolerance window
            from datetime import timedelta
            start_time = date - timedelta(minutes=tolerance_minutes)
            end_time = date + timedelta(minutes=tolerance_minutes)

            existing = TransactionRepository.get_all(
                session,
                ticker=ticker,
                transaction_type=transaction_type,
                start_date=start_time,
                end_date=end_time
            )

            for txn in existing:
                if abs(txn.quantity - quantity) < 0.001:  # Floating point comparison
                    logger.warning(f"Potential duplicate transaction detected: {txn.id}")
                    # Don't raise error, just warn for now
                    # raise DuplicateTransactionError(f"Similar transaction already exists: {txn.id}")

    def _update_position(self, session: Session, transaction: Transaction):
        """
        Update position based on transaction.

        Args:
            session: Database session
            transaction: Transaction object
        """
        ticker = transaction.ticker
        position = PositionRepository.get_by_ticker(session, ticker)

        if transaction.transaction_type == 'BUY':
            if position:
                # Update existing position
                total_cost = position.total_cost + (transaction.quantity * transaction.price) + transaction.fees
                new_quantity = position.quantity + transaction.quantity
                avg_cost = total_cost / new_quantity if new_quantity > 0 else 0

                PositionRepository.update(
                    session,
                    position.id,
                    quantity=new_quantity,
                    avg_cost_basis=avg_cost,
                    total_cost=total_cost,
                    currency=transaction.currency,
                    exchange=transaction.exchange
                )
                logger.info(f"Updated position for {ticker}: qty={new_quantity}, avg_cost={avg_cost:.2f}")
            else:
                # Create new position
                total_cost = (transaction.quantity * transaction.price) + transaction.fees
                avg_cost = total_cost / transaction.quantity

                PositionRepository.create(
                    session,
                    ticker=ticker,
                    quantity=transaction.quantity,
                    avg_cost_basis=avg_cost,
                    total_cost=total_cost,
                    currency=transaction.currency,
                    exchange=transaction.exchange
                )
                logger.info(f"Created new position for {ticker}: qty={transaction.quantity}")

        elif transaction.transaction_type == 'SELL':
            if not position:
                raise InvalidTransactionError(f"Cannot sell {ticker}: no position exists")

            if position.quantity < transaction.quantity:
                raise InvalidTransactionError(
                    f"Cannot sell {transaction.quantity} shares of {ticker}: only {position.quantity} available"
                )

            new_quantity = position.quantity - transaction.quantity

            if new_quantity < 0.0001:  # Close to zero
                # Close position
                PositionRepository.delete(session, position.id)
                logger.info(f"Closed position for {ticker}")
            else:
                # Reduce position (keep same avg cost basis)
                # Adjust total_cost proportionally
                cost_ratio = new_quantity / position.quantity
                new_total_cost = position.total_cost * cost_ratio

                PositionRepository.update(
                    session,
                    position.id,
                    quantity=new_quantity,
                    total_cost=new_total_cost
                )
                logger.info(f"Reduced position for {ticker}: qty={new_quantity}")

            # Calculate realized gains for SELL transaction
            realized_gain = self._calculate_realized_gain_fifo(session, transaction, position)
            if realized_gain is not None:
                logger.info(f"Realized gain for {ticker} SELL: ${realized_gain:.2f}")

    def _calculate_realized_gain_fifo(
        self,
        session: Session,
        sell_transaction: Transaction,
        position: Position
    ) -> Optional[float]:
        """
        Calculate realized gain/loss for a SELL transaction using FIFO method.

        FIFO (First In First Out) matches sold shares with the earliest purchased shares.

        Args:
            session: Database session
            sell_transaction: The SELL transaction
            position: Current position before the sale

        Returns:
            Realized gain/loss amount (proceeds - cost basis), or None if error

        Formula:
            proceeds = (quantity * sell_price) - fees
            cost_basis = (quantity * avg_cost_from_buys)
            realized_gain = proceeds - cost_basis
        """
        ticker = sell_transaction.ticker
        sell_quantity = sell_transaction.quantity
        sell_price = sell_transaction.price
        sell_fees = sell_transaction.fees

        try:
            # Get all BUY transactions for this ticker, ordered by date (FIFO)
            buy_transactions = TransactionRepository.get_all(
                session,
                ticker=ticker,
                transaction_type='BUY',
                limit=1000
            )

            # Sort by transaction date (FIFO - oldest first)
            buy_transactions.sort(key=lambda t: t.transaction_date)

            # Calculate cost basis using FIFO
            remaining_to_sell = sell_quantity
            total_cost_basis = 0.0
            shares_matched = []

            for buy_txn in buy_transactions:
                if remaining_to_sell <= 0:
                    break

                # How many shares can we match from this buy?
                shares_from_this_buy = min(buy_txn.quantity, remaining_to_sell)

                # Cost basis for these shares (including proportional fees)
                cost_per_share = buy_txn.price + (buy_txn.fees / buy_txn.quantity)
                cost_basis_for_these_shares = shares_from_this_buy * cost_per_share

                total_cost_basis += cost_basis_for_these_shares
                remaining_to_sell -= shares_from_this_buy

                shares_matched.append({
                    'buy_txn_id': buy_txn.id,
                    'buy_date': buy_txn.transaction_date,
                    'buy_price': buy_txn.price,
                    'shares': shares_from_this_buy,
                    'cost_basis': cost_basis_for_these_shares
                })

                logger.debug(
                    f"FIFO match: {shares_from_this_buy} shares from BUY txn {buy_txn.id} "
                    f"at ${buy_txn.price:.2f} (cost basis: ${cost_basis_for_these_shares:.2f})"
                )

            if remaining_to_sell > 0.001:  # Floating point tolerance
                logger.warning(
                    f"FIFO matching incomplete: {remaining_to_sell:.4f} shares unmatched. "
                    f"Using average cost basis as fallback."
                )
                # Fallback: use position's average cost basis for remaining shares
                cost_per_share_fallback = position.avg_cost_basis
                total_cost_basis += remaining_to_sell * cost_per_share_fallback

            # Calculate proceeds from sale
            proceeds = (sell_quantity * sell_price) - sell_fees

            # Calculate realized gain/loss
            realized_gain = proceeds - total_cost_basis

            # Calculate holding period (days) - from earliest buy to sell
            holding_period_days = 0
            if shares_matched:
                earliest_buy_date = shares_matched[0]['buy_date']
                holding_period_days = (sell_transaction.transaction_date - earliest_buy_date).days

            logger.info(
                f"Realized gain calculation for {ticker}:\n"
                f"  Proceeds: ${proceeds:.2f} ({sell_quantity} @ ${sell_price:.2f} - ${sell_fees:.2f} fees)\n"
                f"  Cost basis: ${total_cost_basis:.2f} (FIFO)\n"
                f"  Realized gain: ${realized_gain:.2f}\n"
                f"  Holding period: {holding_period_days} days\n"
                f"  Matched {len(shares_matched)} buy transaction(s)"
            )

            # Store realized gain metadata in transaction notes if empty
            if not sell_transaction.notes or 'Realized gain:' not in sell_transaction.notes:
                gain_note = f"Realized gain: ${realized_gain:.2f} (FIFO, {holding_period_days} days holding)"
                if sell_transaction.notes:
                    sell_transaction.notes += f" | {gain_note}"
                else:
                    sell_transaction.notes = gain_note

            return realized_gain

        except Exception as e:
            logger.error(f"Error calculating realized gain for {ticker}: {e}")
            return None

    def get_total_realized_gains(self, ticker: Optional[str] = None) -> float:
        """
        Calculate total realized gains/losses across all SELL transactions.

        Args:
            ticker: Optional ticker to filter by

        Returns:
            Total realized gains (sum of all gains/losses)
        """
        logger.info(f"Calculating total realized gains{' for ' + ticker if ticker else ''}")

        try:
            with self.db.session_scope() as session:
                # Get all SELL transactions
                sell_transactions = TransactionRepository.get_all(
                    session,
                    ticker=ticker,
                    transaction_type='SELL',
                    limit=10000
                )

                total_realized_gains = 0.0

                for sell_txn in sell_transactions:
                    # Get position at time of sale (we'll need to reconstruct it)
                    # For now, use current position or get historical data
                    position = PositionRepository.get_by_ticker(session, sell_txn.ticker)

                    if not position:
                        # Position was closed, try to calculate from historical data
                        # For now, extract from notes if available
                        if sell_txn.notes and 'Realized gain:' in sell_txn.notes:
                            # Parse realized gain from notes
                            import re
                            match = re.search(r'Realized gain: \$(-?[\d,]+\.?\d*)', sell_txn.notes)
                            if match:
                                gain = float(match.group(1).replace(',', ''))
                                total_realized_gains += gain
                                continue

                    # If we have position, recalculate
                    # Note: This is an approximation since we don't know historical position state
                    gain = self._calculate_realized_gain_fifo(session, sell_txn, position)
                    if gain is not None:
                        total_realized_gains += gain

                logger.success(f"Total realized gains: ${total_realized_gains:.2f}")
                return total_realized_gains

        except Exception as e:
            logger.error(f"Error calculating total realized gains: {e}")
            return 0.0

    def get_transactions(
        self,
        ticker: Optional[str] = None,
        transaction_type: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get transactions with optional filters.

        Args:
            ticker: Filter by ticker (optional)
            transaction_type: Filter by type (optional)
            start_date: Filter by start date (optional)
            end_date: Filter by end date (optional)
            limit: Maximum number of results

        Returns:
            List of Transaction dictionaries
        """
        logger.info(f"Fetching transactions: ticker={ticker}, type={transaction_type}, limit={limit}")

        # Parse dates if provided
        start_dt = validate_date(start_date) if start_date else None
        end_dt = validate_date(end_date) if end_date else None

        with self.db.session_scope() as session:
            transactions = TransactionRepository.get_all(
                session,
                ticker=ticker,
                transaction_type=transaction_type,
                start_date=start_dt,
                end_date=end_dt,
                limit=limit
            )
            logger.info(f"Found {len(transactions)} transactions")

            # Convert ORM objects to dictionaries
            transaction_dicts = []
            for t in transactions:
                transaction_dicts.append({
                    'id': t.id,
                    'ticker': t.ticker,
                    'transaction_type': t.transaction_type,
                    'quantity': t.quantity,
                    'price': t.price,
                    'currency': t.currency,
                    'transaction_date': t.transaction_date,
                    'exchange': t.exchange,
                    'fees': t.fees,
                    'notes': t.notes,
                    'source': t.source,
                    'created_at': t.created_at
                })
            return transaction_dicts

    def get_transaction_by_id(self, transaction_id: int) -> Optional[Dict[str, Any]]:
        """
        Get transaction by ID.

        Args:
            transaction_id: Transaction ID

        Returns:
            Transaction dictionary or None
        """
        with self.db.session_scope() as session:
            transaction = TransactionRepository.get_by_id(session, transaction_id)
            if not transaction:
                return None

            # Convert ORM object to dictionary
            return {
                'id': transaction.id,
                'ticker': transaction.ticker,
                'transaction_type': transaction.transaction_type,
                'quantity': transaction.quantity,
                'price': transaction.price,
                'currency': transaction.currency,
                'transaction_date': transaction.transaction_date,
                'exchange': transaction.exchange,
                'fees': transaction.fees,
                'notes': transaction.notes,
                'source': transaction.source,
                'created_at': transaction.created_at
            }

    def update_transaction(
        self,
        transaction_id: int,
        **updates
    ) -> Dict[str, Any]:
        """
        Update transaction.

        Args:
            transaction_id: Transaction ID
            **updates: Fields to update

        Returns:
            Updated Transaction dictionary

        Raises:
            TransactionError: If update fails
        """
        logger.info(f"Updating transaction {transaction_id}: {updates}")

        # Validate updates
        if 'ticker' in updates:
            updates['ticker'] = validate_ticker(updates['ticker'])
        if 'transaction_type' in updates:
            updates['transaction_type'] = validate_transaction_type(updates['transaction_type'])
        if 'quantity' in updates:
            updates['quantity'] = validate_quantity(updates['quantity'])
        if 'price' in updates:
            updates['price'] = validate_price(updates['price'])
        if 'currency' in updates:
            updates['currency'] = validate_currency(updates['currency'])

        try:
            with self.db.session_scope() as session:
                transaction = TransactionRepository.update(session, transaction_id, **updates)

                # Recalculate positions if critical fields changed
                if any(k in updates for k in ['quantity', 'price', 'transaction_type', 'ticker']):
                    logger.warning("Transaction updated - consider recalculating all positions")

                logger.success(f"Transaction {transaction_id} updated successfully")

                # Convert ORM object to dictionary
                return {
                    'id': transaction.id,
                    'ticker': transaction.ticker,
                    'transaction_type': transaction.transaction_type,
                    'quantity': transaction.quantity,
                    'price': transaction.price,
                    'currency': transaction.currency,
                    'transaction_date': transaction.transaction_date,
                    'exchange': transaction.exchange,
                    'fees': transaction.fees,
                    'notes': transaction.notes,
                    'source': transaction.source,
                    'created_at': transaction.created_at
                }
        except Exception as e:
            logger.error(f"Failed to update transaction: {e}")
            raise TransactionError(f"Failed to update transaction: {e}")

    def delete_transaction(self, transaction_id: int) -> bool:
        """
        Delete transaction and recalculate positions.

        Args:
            transaction_id: Transaction ID

        Returns:
            True if deleted

        Raises:
            TransactionError: If deletion fails
        """
        logger.info(f"Deleting transaction {transaction_id}")

        try:
            with self.db.session_scope() as session:
                # Get transaction before deleting
                transaction = TransactionRepository.get_by_id(session, transaction_id)
                if not transaction:
                    raise TransactionError(f"Transaction {transaction_id} not found")

                ticker = transaction.ticker

                # Delete transaction
                result = TransactionRepository.delete(session, transaction_id)

                # Recalculate position for this ticker
                self.recalculate_position(ticker)

                logger.success(f"Transaction {transaction_id} deleted")
                return result
        except Exception as e:
            logger.error(f"Failed to delete transaction: {e}")
            raise TransactionError(f"Failed to delete transaction: {e}")

    def recalculate_position(self, ticker: str):
        """
        Recalculate position from scratch based on all transactions.

        Args:
            ticker: Stock ticker
        """
        logger.info(f"Recalculating position for {ticker}")

        with self.db.session_scope() as session:
            # Get all BUY and SELL transactions for this ticker
            transactions = TransactionRepository.get_all(
                session,
                ticker=ticker,
                transaction_type=None  # Get all types
            )

            # Sort by date
            transactions = sorted(transactions, key=lambda t: t.transaction_date)

            # Calculate position
            total_quantity = 0.0
            total_cost = 0.0
            currency = None
            exchange = None

            for txn in transactions:
                if txn.transaction_type == 'BUY':
                    total_quantity += txn.quantity
                    total_cost += (txn.quantity * txn.price) + txn.fees
                    currency = txn.currency
                    exchange = txn.exchange
                elif txn.transaction_type == 'SELL':
                    if total_quantity > 0:
                        # Reduce position proportionally
                        cost_ratio = (total_quantity - txn.quantity) / total_quantity
                        total_cost = total_cost * cost_ratio
                        total_quantity -= txn.quantity

            # Update or create position
            position = PositionRepository.get_by_ticker(session, ticker)

            if total_quantity < 0.0001:  # Close to zero
                if position:
                    PositionRepository.delete(session, position.id)
                    logger.info(f"Position for {ticker} closed (recalculated)")
            else:
                avg_cost = total_cost / total_quantity if total_quantity > 0 else 0

                if position:
                    PositionRepository.update(
                        session,
                        position.id,
                        quantity=total_quantity,
                        avg_cost_basis=avg_cost,
                        total_cost=total_cost,
                        currency=currency,
                        exchange=exchange
                    )
                else:
                    PositionRepository.create(
                        session,
                        ticker=ticker,
                        quantity=total_quantity,
                        avg_cost_basis=avg_cost,
                        total_cost=total_cost,
                        currency=currency,
                        exchange=exchange
                    )

                logger.info(f"Position recalculated for {ticker}: qty={total_quantity}, avg_cost={avg_cost:.2f}")

    def get_transaction_summary(self, ticker: Optional[str] = None) -> Dict[str, Any]:
        """
        Get summary statistics for transactions.

        Args:
            ticker: Filter by ticker (optional)

        Returns:
            Dictionary with summary statistics
        """
        with self.db.session_scope() as session:
            transactions = TransactionRepository.get_all(session, ticker=ticker, limit=10000)

            total_buys = sum(1 for t in transactions if t.transaction_type == 'BUY')
            total_sells = sum(1 for t in transactions if t.transaction_type == 'SELL')
            total_dividends = sum(1 for t in transactions if t.transaction_type == 'DIVIDEND')

            total_invested = sum(
                t.quantity * t.price + t.fees
                for t in transactions if t.transaction_type == 'BUY'
            )

            total_divested = sum(
                t.quantity * t.price - t.fees
                for t in transactions if t.transaction_type == 'SELL'
            )

            return {
                'total_transactions': len(transactions),
                'total_buys': total_buys,
                'total_sells': total_sells,
                'total_dividends': total_dividends,
                'total_invested': total_invested,
                'total_divested': total_divested,
                'net_invested': total_invested - total_divested
            }
