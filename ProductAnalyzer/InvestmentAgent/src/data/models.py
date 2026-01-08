"""
SQLAlchemy database models for the Investment Agent.
Defines all database tables and relationships.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class Transaction(Base):
    """
    Individual transaction record.
    Stores all buy, sell, dividend, and fee transactions.
    """
    __tablename__ = 'transactions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, index=True)
    transaction_type = Column(String(20), nullable=False)  # BUY, SELL, DIVIDEND, FEE
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    currency = Column(String(3), default='USD')  # USD, EUR, CZK, GBP
    transaction_date = Column(DateTime, nullable=False, index=True)
    exchange = Column(String(10))  # NYSE, NASDAQ, PSE, LSE, etc.
    fees = Column(Float, default=0.0)
    notes = Column(String(500))
    source = Column(String(20), default='manual')  # manual, google_sheets, import
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Composite index for common queries
    __table_args__ = (
        Index('idx_ticker_date', 'ticker', 'transaction_date'),
        Index('idx_type_date', 'transaction_type', 'transaction_date'),
    )

    def __repr__(self):
        return f"<Transaction(id={self.id}, ticker={self.ticker}, type={self.transaction_type}, qty={self.quantity}, date={self.transaction_date})>"


class Position(Base):
    """
    Current portfolio position (computed/materialized view).
    Represents current holdings aggregated from transactions.
    """
    __tablename__ = 'positions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), unique=True, nullable=False, index=True)
    quantity = Column(Float, nullable=False)
    avg_cost_basis = Column(Float, nullable=False)  # Average purchase price
    total_cost = Column(Float, nullable=False)  # Total amount invested
    currency = Column(String(3))
    exchange = Column(String(10))
    sector = Column(String(50))
    industry = Column(String(50))
    asset_type = Column(String(20))  # STOCK, ETF, FUND
    company_name = Column(String(200))
    last_updated = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Position(ticker={self.ticker}, qty={self.quantity}, avg_cost={self.avg_cost_basis})>"


class MarketDataCache(Base):
    """
    Cache for market data to reduce API calls.
    Stores current prices, fundamentals, and market info.
    """
    __tablename__ = 'market_data_cache'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, index=True)
    price = Column(Float, nullable=False)
    currency = Column(String(3))
    change_percent = Column(Float)
    volume = Column(Integer)
    market_cap = Column(Float)
    pe_ratio = Column(Float)
    dividend_yield = Column(Float)
    sector = Column(String(50))
    industry = Column(String(50))
    beta = Column(Float)
    fifty_two_week_high = Column(Float)
    fifty_two_week_low = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        Index('idx_ticker_timestamp', 'ticker', 'timestamp'),
    )

    def __repr__(self):
        return f"<MarketDataCache(ticker={self.ticker}, price={self.price}, timestamp={self.timestamp})>"


class Report(Base):
    """
    Generated report metadata and key metrics.
    Stores information about each generated portfolio report.
    """
    __tablename__ = 'reports'

    id = Column(Integer, primary_key=True, autoincrement=True)
    report_date = Column(DateTime, nullable=False, index=True)
    report_type = Column(String(20), default='full')  # full, summary, quick
    file_path = Column(String(500))
    portfolio_value = Column(Float)
    total_cost_basis = Column(Float)
    total_return = Column(Float)
    total_return_percent = Column(Float)
    positions_count = Column(Integer)

    # Store key metrics as JSON for historical tracking
    metrics = Column(JSON)  # {sharpe_ratio, volatility, beta, max_drawdown, etc.}

    # Store sector allocation as JSON
    sector_allocation = Column(JSON)

    # Store top holdings as JSON
    top_holdings = Column(JSON)

    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Report(id={self.id}, date={self.report_date}, value={self.portfolio_value})>"


class ConversationHistory(Base):
    """
    Conversation memory storage for LangGraph checkpoints.
    Used by SqliteSaver for persistent conversation state.
    """
    __tablename__ = 'conversation_history'

    id = Column(Integer, primary_key=True, autoincrement=True)
    thread_id = Column(String(100), nullable=False, index=True)
    checkpoint_id = Column(String(100), nullable=False, index=True)
    parent_checkpoint_id = Column(String(100))
    state = Column(JSON)  # Serialized AgentState
    checkpoint_metadata = Column(JSON)  # Additional metadata (renamed from 'metadata' to avoid SQLAlchemy conflict)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        Index('idx_thread_checkpoint', 'thread_id', 'checkpoint_id'),
    )

    def __repr__(self):
        return f"<ConversationHistory(thread={self.thread_id}, checkpoint={self.checkpoint_id})>"


class CurrencyRate(Base):
    """
    Currency exchange rates cache.
    Stores historical exchange rates for multi-currency support.
    """
    __tablename__ = 'currency_rates'

    id = Column(Integer, primary_key=True, autoincrement=True)
    base_currency = Column(String(3), nullable=False, index=True)
    target_currency = Column(String(3), nullable=False, index=True)
    rate = Column(Float, nullable=False)
    date = Column(DateTime, nullable=False, index=True)
    source = Column(String(20), default='api')  # api, manual
    timestamp = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_currency_pair_date', 'base_currency', 'target_currency', 'date'),
    )

    def __repr__(self):
        return f"<CurrencyRate({self.base_currency}/{self.target_currency}={self.rate}, date={self.date})>"


class UserPreferences(Base):
    """
    User investment preferences and settings.
    Stores risk tolerance, investment goals, and other personalization settings.
    """
    __tablename__ = 'user_preferences'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(50), default='default', unique=True, nullable=False)

    # Investment strategy
    risk_tolerance = Column(String(20), default='balanced')  # conservative, balanced, aggressive
    investment_goals = Column(JSON)  # ["growth", "income", "preservation", "speculation"]
    time_horizon_years = Column(Integer, default=10)  # Investment time horizon

    # Reporting preferences
    base_currency = Column(String(3), default='USD')  # Preferred currency for reports
    benchmark_ticker = Column(String(10), default='SPY')  # Comparison benchmark

    # Notification settings
    alert_threshold_percent = Column(Float, default=10.0)  # Alert on X% change
    enable_notifications = Column(Integer, default=1)  # Boolean: 0=off, 1=on

    # Display preferences
    decimal_places = Column(Integer, default=2)  # Precision for monetary values
    date_format = Column(String(20), default='%Y-%m-%d')  # Date display format

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<UserPreferences(user_id={self.user_id}, risk={self.risk_tolerance}, currency={self.base_currency})>"


class NewsCache(Base):
    """
    Cache for market news articles.
    Stores news for context in recommendations.
    """
    __tablename__ = 'news_cache'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), index=True)  # NULL for general market news
    headline = Column(String(500), nullable=False)
    summary = Column(String(2000))
    url = Column(String(500))
    published_date = Column(DateTime, nullable=False)
    source = Column(String(100))
    sentiment = Column(String(20))  # positive, negative, neutral
    relevance_score = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        Index('idx_ticker_published', 'ticker', 'published_date'),
    )

    def __repr__(self):
        return f"<NewsCache(ticker={self.ticker}, headline={self.headline[:50]}...)>"


class PriceHistory(Base):
    """
    Historical price data for performance calculations.
    Stores daily OHLC data for positions and benchmarks.
    """
    __tablename__ = 'price_history'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    open_price = Column(Float)
    high_price = Column(Float)
    low_price = Column(Float)
    close_price = Column(Float, nullable=False)
    volume = Column(Integer)
    adjusted_close = Column(Float)  # For dividend/split adjustments
    currency = Column(String(3))
    source = Column(String(20), default='api')
    timestamp = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_ticker_date_unique', 'ticker', 'date', unique=True),
    )

    def __repr__(self):
        return f"<PriceHistory(ticker={self.ticker}, date={self.date}, close={self.close_price})>"
