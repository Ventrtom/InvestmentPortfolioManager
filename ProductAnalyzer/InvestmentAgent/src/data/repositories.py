"""
Repository layer for database CRUD operations.
Provides clean interface for data access.
"""

from typing import List, Optional, Dict
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func

from .models import (
    Transaction, Position, MarketDataCache, Report,
    ConversationHistory, CurrencyRate, NewsCache, PriceHistory
)


class TransactionRepository:
    """Repository for Transaction CRUD operations."""

    @staticmethod
    def create(session: Session, **kwargs) -> Transaction:
        """Create a new transaction."""
        transaction = Transaction(**kwargs)
        session.add(transaction)
        session.flush()
        return transaction

    @staticmethod
    def get_by_id(session: Session, transaction_id: int) -> Optional[Transaction]:
        """Get transaction by ID."""
        return session.query(Transaction).filter(Transaction.id == transaction_id).first()

    @staticmethod
    def get_all(
        session: Session,
        ticker: Optional[str] = None,
        transaction_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Transaction]:
        """
        Get transactions with optional filters.

        Args:
            session: Database session
            ticker: Filter by ticker symbol
            transaction_type: Filter by type (BUY, SELL, DIVIDEND, FEE)
            start_date: Filter transactions after this date
            end_date: Filter transactions before this date
            limit: Maximum number of results
            offset: Skip first N results

        Returns:
            List of Transaction objects
        """
        query = session.query(Transaction)

        if ticker:
            query = query.filter(Transaction.ticker == ticker.upper())
        if transaction_type:
            query = query.filter(Transaction.transaction_type == transaction_type.upper())
        if start_date:
            query = query.filter(Transaction.transaction_date >= start_date)
        if end_date:
            query = query.filter(Transaction.transaction_date <= end_date)

        query = query.order_by(desc(Transaction.transaction_date))
        query = query.limit(limit).offset(offset)

        return query.all()

    @staticmethod
    def update(session: Session, transaction_id: int, **kwargs) -> Optional[Transaction]:
        """Update transaction by ID."""
        transaction = TransactionRepository.get_by_id(session, transaction_id)
        if transaction:
            for key, value in kwargs.items():
                if hasattr(transaction, key):
                    setattr(transaction, key, value)
            session.flush()
        return transaction

    @staticmethod
    def delete(session: Session, transaction_id: int) -> bool:
        """Delete transaction by ID."""
        transaction = TransactionRepository.get_by_id(session, transaction_id)
        if transaction:
            session.delete(transaction)
            session.flush()
            return True
        return False

    @staticmethod
    def get_tickers(session: Session) -> List[str]:
        """Get list of unique tickers."""
        result = session.query(Transaction.ticker).distinct().all()
        return [r[0] for r in result]


class PositionRepository:
    """Repository for Position CRUD operations."""

    @staticmethod
    def create(session: Session, **kwargs) -> Position:
        """Create new position."""
        position = Position(**kwargs)
        session.add(position)
        session.flush()
        return position

    @staticmethod
    def update(session: Session, position_id: int, **kwargs) -> Optional[Position]:
        """Update position by ID."""
        position = session.query(Position).filter(Position.id == position_id).first()
        if position:
            for key, value in kwargs.items():
                if hasattr(position, key):
                    setattr(position, key, value)
            position.last_updated = datetime.utcnow()
            session.flush()
        return position

    @staticmethod
    def create_or_update(session: Session, ticker: str, **kwargs) -> Position:
        """Create new position or update existing."""
        position = session.query(Position).filter(Position.ticker == ticker).first()

        if position:
            for key, value in kwargs.items():
                if hasattr(position, key):
                    setattr(position, key, value)
            position.last_updated = datetime.utcnow()
        else:
            position = Position(ticker=ticker, **kwargs)
            session.add(position)

        session.flush()
        return position

    @staticmethod
    def get_by_ticker(session: Session, ticker: str) -> Optional[Position]:
        """Get position by ticker."""
        return session.query(Position).filter(Position.ticker == ticker).first()

    @staticmethod
    def get_all(session: Session) -> List[Position]:
        """Get all current positions."""
        return session.query(Position).filter(Position.quantity > 0).all()

    @staticmethod
    def delete(session: Session, position_id: int) -> bool:
        """Delete position by ID."""
        position = session.query(Position).filter(Position.id == position_id).first()
        if position:
            session.delete(position)
            session.flush()
            return True
        return False


class MarketDataRepository:
    """Repository for MarketDataCache CRUD operations."""

    @staticmethod
    def create(session: Session, **kwargs) -> MarketDataCache:
        """Create new market data cache entry."""
        cache = MarketDataCache(**kwargs)
        session.add(cache)
        session.flush()
        return cache

    @staticmethod
    def get_all(session: Session, ticker: Optional[str] = None) -> List[MarketDataCache]:
        """Get all market data cache entries."""
        query = session.query(MarketDataCache)
        if ticker:
            query = query.filter(MarketDataCache.ticker == ticker)
        return query.all()

    @staticmethod
    def create_or_update(session: Session, ticker: str, **kwargs) -> MarketDataCache:
        """Create or update market data cache."""
        # Delete old cache entries for this ticker
        session.query(MarketDataCache).filter(
            MarketDataCache.ticker == ticker
        ).delete()

        # Create new entry
        cache = MarketDataCache(ticker=ticker, **kwargs)
        session.add(cache)
        session.flush()
        return cache

    @staticmethod
    def get_latest(session: Session, ticker: str, cutoff_time: datetime) -> Optional[MarketDataCache]:
        """
        Get latest market data for ticker if not expired.

        Args:
            session: Database session
            ticker: Ticker symbol
            cutoff_time: Cutoff datetime (data older than this is considered stale)

        Returns:
            MarketDataCache object or None if expired/not found
        """
        return session.query(MarketDataCache).filter(
            and_(
                MarketDataCache.ticker == ticker,
                MarketDataCache.timestamp >= cutoff_time
            )
        ).order_by(desc(MarketDataCache.timestamp)).first()

    @staticmethod
    def get_multiple(session: Session, tickers: List[str], max_age_minutes: int = 15) -> List[MarketDataCache]:
        """Get latest market data for multiple tickers."""
        cutoff_time = datetime.utcnow() - timedelta(minutes=max_age_minutes)

        return session.query(MarketDataCache).filter(
            and_(
                MarketDataCache.ticker.in_(tickers),
                MarketDataCache.timestamp >= cutoff_time
            )
        ).all()


class ReportRepository:
    """Repository for Report CRUD operations."""

    @staticmethod
    def create(session: Session, **kwargs) -> Report:
        """Create new report."""
        report = Report(**kwargs)
        session.add(report)
        session.flush()
        return report

    @staticmethod
    def get_latest(session: Session) -> Optional[Report]:
        """Get most recent report."""
        return session.query(Report).order_by(desc(Report.report_date)).first()

    @staticmethod
    def get_by_date_range(
        session: Session,
        start_date: datetime,
        end_date: datetime
    ) -> List[Report]:
        """Get reports within date range."""
        return session.query(Report).filter(
            and_(
                Report.report_date >= start_date,
                Report.report_date <= end_date
            )
        ).order_by(desc(Report.report_date)).all()

    @staticmethod
    def get_previous_report(session: Session, current_date: datetime) -> Optional[Report]:
        """Get the report immediately before given date."""
        return session.query(Report).filter(
            Report.report_date < current_date
        ).order_by(desc(Report.report_date)).first()


class CurrencyRateRepository:
    """Repository for CurrencyRate CRUD operations."""

    @staticmethod
    def create(session: Session, **kwargs) -> CurrencyRate:
        """Create new currency rate."""
        rate = CurrencyRate(**kwargs)
        session.add(rate)
        session.flush()
        return rate

    @staticmethod
    def get_latest(
        session: Session,
        base_currency: str,
        target_currency: str,
        cutoff_time: datetime
    ) -> Optional[CurrencyRate]:
        """Get latest currency rate after cutoff time."""
        return session.query(CurrencyRate).filter(
            and_(
                CurrencyRate.base_currency == base_currency,
                CurrencyRate.target_currency == target_currency,
                CurrencyRate.timestamp >= cutoff_time
            )
        ).order_by(desc(CurrencyRate.timestamp)).first()

    @staticmethod
    def get_by_date(
        session: Session,
        base_currency: str,
        target_currency: str,
        date: datetime
    ) -> Optional[CurrencyRate]:
        """Get currency rate for specific date."""
        return session.query(CurrencyRate).filter(
            and_(
                CurrencyRate.base_currency == base_currency,
                CurrencyRate.target_currency == target_currency,
                func.date(CurrencyRate.date) == date.date()
            )
        ).first()

    @staticmethod
    def create_or_update(
        session: Session,
        base_currency: str,
        target_currency: str,
        rate: float,
        date: datetime
    ) -> CurrencyRate:
        """Create or update currency rate."""
        # Check if rate exists for this date
        existing = session.query(CurrencyRate).filter(
            and_(
                CurrencyRate.base_currency == base_currency,
                CurrencyRate.target_currency == target_currency,
                func.date(CurrencyRate.date) == date.date()
            )
        ).first()

        if existing:
            existing.rate = rate
            existing.timestamp = datetime.utcnow()
            session.flush()
            return existing
        else:
            new_rate = CurrencyRate(
                base_currency=base_currency,
                target_currency=target_currency,
                rate=rate,
                date=date
            )
            session.add(new_rate)
            session.flush()
            return new_rate

    @staticmethod
    def get_latest_rate(
        session: Session,
        base_currency: str,
        target_currency: str,
        max_age_days: int = 7
    ) -> Optional[float]:
        """
        Get latest exchange rate.

        Args:
            session: Database session
            base_currency: Base currency code (e.g., 'USD')
            target_currency: Target currency code (e.g., 'EUR')
            max_age_days: Maximum age of rate in days

        Returns:
            Exchange rate or None if not found
        """
        # Same currency
        if base_currency == target_currency:
            return 1.0

        cutoff_date = datetime.utcnow() - timedelta(days=max_age_days)

        rate_record = session.query(CurrencyRate).filter(
            and_(
                CurrencyRate.base_currency == base_currency,
                CurrencyRate.target_currency == target_currency,
                CurrencyRate.date >= cutoff_date
            )
        ).order_by(desc(CurrencyRate.date)).first()

        if rate_record:
            return rate_record.rate

        # Try inverse rate
        inverse_record = session.query(CurrencyRate).filter(
            and_(
                CurrencyRate.base_currency == target_currency,
                CurrencyRate.target_currency == base_currency,
                CurrencyRate.date >= cutoff_date
            )
        ).order_by(desc(CurrencyRate.date)).first()

        if inverse_record:
            return 1.0 / inverse_record.rate

        return None


class NewsRepository:
    """Repository for NewsCache CRUD operations."""

    @staticmethod
    def create(session: Session, **kwargs) -> NewsCache:
        """Create news cache entry."""
        news = NewsCache(**kwargs)
        session.add(news)
        session.flush()
        return news

    @staticmethod
    def get_recent_news(
        session: Session,
        ticker: Optional[str] = None,
        hours: int = 24,
        limit: int = 10
    ) -> List[NewsCache]:
        """Get recent news articles."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)

        query = session.query(NewsCache).filter(NewsCache.published_date >= cutoff_time)

        if ticker:
            query = query.filter(or_(
                NewsCache.ticker == ticker,
                NewsCache.ticker.is_(None)  # General market news
            ))

        return query.order_by(desc(NewsCache.published_date)).limit(limit).all()


class PriceHistoryRepository:
    """Repository for PriceHistory CRUD operations."""

    @staticmethod
    def create_or_update(session: Session, ticker: str, date: datetime, **kwargs) -> PriceHistory:
        """Create or update price history entry."""
        existing = session.query(PriceHistory).filter(
            and_(
                PriceHistory.ticker == ticker,
                func.date(PriceHistory.date) == date.date()
            )
        ).first()

        if existing:
            for key, value in kwargs.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
            session.flush()
            return existing
        else:
            price = PriceHistory(ticker=ticker, date=date, **kwargs)
            session.add(price)
            session.flush()
            return price

    @staticmethod
    def get_history(
        session: Session,
        ticker: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 365
    ) -> List[PriceHistory]:
        """Get price history for ticker."""
        query = session.query(PriceHistory).filter(PriceHistory.ticker == ticker)

        if start_date:
            query = query.filter(PriceHistory.date >= start_date)
        if end_date:
            query = query.filter(PriceHistory.date <= end_date)

        return query.order_by(PriceHistory.date).limit(limit).all()

    @staticmethod
    def get_latest_price(session: Session, ticker: str) -> Optional[PriceHistory]:
        """Get most recent price for ticker."""
        return session.query(PriceHistory).filter(
            PriceHistory.ticker == ticker
        ).order_by(desc(PriceHistory.date)).first()
