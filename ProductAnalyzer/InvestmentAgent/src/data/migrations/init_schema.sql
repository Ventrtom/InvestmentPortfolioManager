-- Investment Agent Database Schema
-- SQLite initialization script
-- This creates all tables with proper indexes for optimal performance

-- Transactions table
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker VARCHAR(10) NOT NULL,
    transaction_type VARCHAR(20) NOT NULL,
    quantity REAL NOT NULL,
    price REAL NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    transaction_date DATETIME NOT NULL,
    exchange VARCHAR(10),
    fees REAL DEFAULT 0.0,
    notes TEXT,
    source VARCHAR(20) DEFAULT 'manual',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_ticker ON transactions(ticker);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_ticker_date ON transactions(ticker, transaction_date);
CREATE INDEX IF NOT EXISTS idx_type_date ON transactions(transaction_type, transaction_date);

-- Positions table (current holdings)
CREATE TABLE IF NOT EXISTS positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker VARCHAR(10) UNIQUE NOT NULL,
    quantity REAL NOT NULL,
    avg_cost_basis REAL NOT NULL,
    total_cost REAL NOT NULL,
    currency VARCHAR(3),
    exchange VARCHAR(10),
    sector VARCHAR(50),
    industry VARCHAR(50),
    asset_type VARCHAR(20),
    company_name VARCHAR(200),
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_positions_ticker ON positions(ticker);

-- Market data cache
CREATE TABLE IF NOT EXISTS market_data_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker VARCHAR(10) NOT NULL,
    price REAL NOT NULL,
    currency VARCHAR(3),
    change_percent REAL,
    volume INTEGER,
    market_cap REAL,
    pe_ratio REAL,
    dividend_yield REAL,
    sector VARCHAR(50),
    industry VARCHAR(50),
    beta REAL,
    fifty_two_week_high REAL,
    fifty_two_week_low REAL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_market_cache_ticker ON market_data_cache(ticker);
CREATE INDEX IF NOT EXISTS idx_market_cache_timestamp ON market_data_cache(timestamp);
CREATE INDEX IF NOT EXISTS idx_ticker_timestamp ON market_data_cache(ticker, timestamp);

-- Reports
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date DATETIME NOT NULL,
    report_type VARCHAR(20) DEFAULT 'full',
    file_path VARCHAR(500),
    portfolio_value REAL,
    total_cost_basis REAL,
    total_return REAL,
    total_return_percent REAL,
    positions_count INTEGER,
    metrics JSON,
    sector_allocation JSON,
    top_holdings JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_reports_date ON reports(report_date);

-- Conversation history (for LangGraph checkpoints)
CREATE TABLE IF NOT EXISTS conversation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id VARCHAR(100) NOT NULL,
    checkpoint_id VARCHAR(100) NOT NULL,
    parent_checkpoint_id VARCHAR(100),
    state JSON,
    checkpoint_metadata JSON,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_conversation_thread ON conversation_history(thread_id);
CREATE INDEX IF NOT EXISTS idx_conversation_checkpoint ON conversation_history(checkpoint_id);
CREATE INDEX IF NOT EXISTS idx_thread_checkpoint ON conversation_history(thread_id, checkpoint_id);
CREATE INDEX IF NOT EXISTS idx_conversation_timestamp ON conversation_history(timestamp);

-- Currency rates cache
CREATE TABLE IF NOT EXISTS currency_rates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    base_currency VARCHAR(3) NOT NULL,
    target_currency VARCHAR(3) NOT NULL,
    rate REAL NOT NULL,
    date DATETIME NOT NULL,
    source VARCHAR(20) DEFAULT 'api',
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_currency_base ON currency_rates(base_currency);
CREATE INDEX IF NOT EXISTS idx_currency_target ON currency_rates(target_currency);
CREATE INDEX IF NOT EXISTS idx_currency_date ON currency_rates(date);
CREATE INDEX IF NOT EXISTS idx_currency_pair_date ON currency_rates(base_currency, target_currency, date);

-- News cache
CREATE TABLE IF NOT EXISTS news_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker VARCHAR(10),
    headline VARCHAR(500) NOT NULL,
    summary TEXT,
    url VARCHAR(500),
    published_date DATETIME NOT NULL,
    source VARCHAR(100),
    sentiment VARCHAR(20),
    relevance_score REAL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_news_ticker ON news_cache(ticker);
CREATE INDEX IF NOT EXISTS idx_news_published ON news_cache(published_date);
CREATE INDEX IF NOT EXISTS idx_ticker_published ON news_cache(ticker, published_date);
CREATE INDEX IF NOT EXISTS idx_news_timestamp ON news_cache(timestamp);

-- Price history
CREATE TABLE IF NOT EXISTS price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker VARCHAR(10) NOT NULL,
    date DATETIME NOT NULL,
    open_price REAL,
    high_price REAL,
    low_price REAL,
    close_price REAL NOT NULL,
    volume INTEGER,
    adjusted_close REAL,
    currency VARCHAR(3),
    source VARCHAR(20) DEFAULT 'api',
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_price_ticker ON price_history(ticker);
CREATE INDEX IF NOT EXISTS idx_price_date ON price_history(date);
CREATE UNIQUE INDEX IF NOT EXISTS idx_ticker_date_unique ON price_history(ticker, date);

-- Triggers for updated_at timestamp
CREATE TRIGGER IF NOT EXISTS update_transactions_timestamp
AFTER UPDATE ON transactions
BEGIN
    UPDATE transactions SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS update_positions_timestamp
AFTER UPDATE ON positions
BEGIN
    UPDATE positions SET last_updated = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
