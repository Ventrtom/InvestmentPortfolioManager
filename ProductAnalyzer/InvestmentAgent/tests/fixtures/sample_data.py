"""
Sample Data Generation for Tests
Provides deterministic test data for reproducible testing.
"""

import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Fixed seed for all random data generation
SEED = 42


def generate_sample_returns(n: int = 252, mean: float = 0.001, std: float = 0.02) -> List[float]:
    """
    Generate deterministic returns data for testing.

    Args:
        n: Number of returns to generate (default: 252 trading days)
        mean: Mean return (default: 0.1% daily)
        std: Standard deviation (default: 2% daily volatility)

    Returns:
        List of daily returns
    """
    np.random.seed(SEED)
    return np.random.normal(mean, std, n).tolist()


def generate_sample_portfolio() -> List[Dict[str, Any]]:
    """
    Fixed portfolio for reproducible tests.

    Returns:
        List of position dictionaries with consistent data
    """
    return [
        {
            "ticker": "AAPL",
            "quantity": 10.0,
            "avg_cost_basis": 150.00,
            "current_value_base_currency": 1755.00,
            "sector": "Technology",
            "asset_type": "STOCK",
            "currency": "USD",
            "exchange": "NASDAQ",
            "unrealized_gain": 255.00,
            "unrealized_gain_percent": 17.0
        },
        {
            "ticker": "MSFT",
            "quantity": 5.0,
            "avg_cost_basis": 380.00,
            "current_value_base_currency": 2100.00,
            "sector": "Technology",
            "asset_type": "STOCK",
            "currency": "USD",
            "exchange": "NASDAQ",
            "unrealized_gain": 200.00,
            "unrealized_gain_percent": 10.53
        },
        {
            "ticker": "VTI",
            "quantity": 15.0,
            "avg_cost_basis": 200.00,
            "current_value_base_currency": 3300.00,
            "sector": "Diversified",
            "asset_type": "ETF",
            "currency": "USD",
            "exchange": "NYSE",
            "unrealized_gain": 300.00,
            "unrealized_gain_percent": 10.0
        },
        {
            "ticker": "JPM",
            "quantity": 8.0,
            "avg_cost_basis": 145.00,
            "current_value_base_currency": 1280.00,
            "sector": "Financials",
            "asset_type": "STOCK",
            "currency": "USD",
            "exchange": "NYSE",
            "unrealized_gain": 120.00,
            "unrealized_gain_percent": 10.34
        }
    ]


def generate_sample_transactions() -> List[Dict[str, Any]]:
    """
    Generate sample transaction history.

    Returns:
        List of transaction dictionaries
    """
    return [
        {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 10.0,
            "price": 150.00,
            "transaction_date": datetime(2024, 1, 15),
            "currency": "USD",
            "exchange": "NASDAQ",
            "fees": 5.00,
            "notes": "Initial AAPL purchase"
        },
        {
            "ticker": "MSFT",
            "transaction_type": "BUY",
            "quantity": 5.0,
            "price": 380.00,
            "transaction_date": datetime(2024, 1, 20),
            "currency": "USD",
            "exchange": "NASDAQ",
            "fees": 3.00,
            "notes": "Initial MSFT purchase"
        },
        {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 5.0,
            "price": 155.00,
            "transaction_date": datetime(2024, 2, 10),
            "currency": "USD",
            "exchange": "NASDAQ",
            "fees": 2.50,
            "notes": "Additional AAPL"
        },
        {
            "ticker": "VTI",
            "transaction_type": "BUY",
            "quantity": 15.0,
            "price": 200.00,
            "transaction_date": datetime(2024, 2, 15),
            "currency": "USD",
            "exchange": "NYSE",
            "fees": 0.00,
            "notes": "ETF purchase - no fees"
        },
        {
            "ticker": "AAPL",
            "transaction_type": "SELL",
            "quantity": 5.0,
            "price": 170.00,
            "transaction_date": datetime(2024, 3, 1),
            "currency": "USD",
            "exchange": "NASDAQ",
            "fees": 2.50,
            "notes": "Partial AAPL sale"
        },
        {
            "ticker": "JPM",
            "transaction_type": "BUY",
            "quantity": 8.0,
            "price": 145.00,
            "transaction_date": datetime(2024, 3, 15),
            "currency": "USD",
            "exchange": "NYSE",
            "fees": 4.00,
            "notes": "JPM entry"
        }
    ]


def generate_portfolio_history(days: int = 100, base_value: float = 10000.0) -> List[Dict[str, Any]]:
    """
    Generate sample portfolio value history with realistic patterns.

    Args:
        days: Number of days of history
        base_value: Starting portfolio value

    Returns:
        List of dictionaries with date and value
    """
    np.random.seed(SEED)

    dates = [datetime(2024, 1, 1) + timedelta(days=i) for i in range(days)]
    values = []

    # Simulate portfolio with growth, volatility, and a drawdown
    for i in range(days):
        if i < 30:
            # Initial growth phase
            trend = base_value + (i * 100)
            noise = np.random.normal(0, 50)
            value = trend + noise
        elif i < 60:
            # Drawdown phase
            peak = base_value + (30 * 100)
            drawdown_pct = ((i - 30) / 30) * 0.15  # 15% max drawdown
            trend = peak * (1 - drawdown_pct)
            noise = np.random.normal(0, 100)
            value = trend + noise
        else:
            # Recovery phase
            bottom = base_value + (30 * 100) * 0.85
            recovery = bottom + ((i - 60) * 120)
            noise = np.random.normal(0, 80)
            value = recovery + noise

        values.append(max(value, base_value * 0.5))  # Floor at 50% of base

    return [
        {
            "date": d.strftime("%Y-%m-%d"),
            "value": round(v, 2)
        }
        for d, v in zip(dates, values)
    ]


def generate_benchmark_returns(n: int = 252) -> List[float]:
    """
    Generate deterministic benchmark returns (e.g., S&P 500).

    Args:
        n: Number of returns

    Returns:
        List of daily benchmark returns
    """
    np.random.seed(SEED + 1)  # Different seed for benchmark
    return np.random.normal(0.0008, 0.012, n).tolist()


def generate_price_history(ticker: str, days: int = 365) -> List[Dict[str, Any]]:
    """
    Generate sample price history for a ticker.

    Args:
        ticker: Stock ticker symbol
        days: Number of days of history

    Returns:
        List of dictionaries with date, open, high, low, close, volume
    """
    np.random.seed(SEED + hash(ticker) % 1000)

    # Base prices for different tickers
    base_prices = {
        "AAPL": 150.0,
        "MSFT": 380.0,
        "VTI": 200.0,
        "JPM": 145.0,
        "GOOGL": 140.0
    }

    base_price = base_prices.get(ticker, 100.0)
    dates = [datetime(2023, 1, 1) + timedelta(days=i) for i in range(days)]

    prices = []
    current_price = base_price

    for i, date in enumerate(dates):
        # Random daily return
        daily_return = np.random.normal(0.001, 0.02)
        current_price *= (1 + daily_return)

        # OHLC with realistic spreads
        open_price = current_price * (1 + np.random.uniform(-0.005, 0.005))
        high_price = max(open_price, current_price) * (1 + abs(np.random.normal(0, 0.01)))
        low_price = min(open_price, current_price) * (1 - abs(np.random.normal(0, 0.01)))
        close_price = current_price

        volume = int(np.random.uniform(1_000_000, 10_000_000))

        prices.append({
            "date": date.strftime("%Y-%m-%d"),
            "open": round(open_price, 2),
            "high": round(high_price, 2),
            "low": round(low_price, 2),
            "close": round(close_price, 2),
            "volume": volume
        })

    return prices


def generate_sector_allocation() -> Dict[str, float]:
    """
    Generate sample sector allocation percentages.

    Returns:
        Dictionary of sector: percentage
    """
    return {
        "Technology": 60.0,
        "Financials": 15.0,
        "Healthcare": 10.0,
        "Consumer": 5.0,
        "Energy": 5.0,
        "Other": 5.0
    }


def generate_market_data_response(ticker: str) -> Dict[str, Any]:
    """
    Generate mock market data API response.

    Args:
        ticker: Stock ticker symbol

    Returns:
        Dictionary mimicking market data API response
    """
    prices = {
        "AAPL": 175.50,
        "MSFT": 420.00,
        "VTI": 220.00,
        "JPM": 160.00,
        "GOOGL": 145.00
    }

    return {
        "ticker": ticker,
        "price": prices.get(ticker, 100.0),
        "currency": "USD",
        "change": round(np.random.uniform(-5, 5), 2),
        "change_percent": round(np.random.uniform(-3, 3), 2),
        "volume": int(np.random.uniform(1_000_000, 50_000_000)),
        "market_cap": int(np.random.uniform(50_000_000_000, 3_000_000_000_000)),
        "pe_ratio": round(np.random.uniform(15, 35), 2),
        "dividend_yield": round(np.random.uniform(0, 3), 2),
        "52_week_high": prices.get(ticker, 100.0) * 1.2,
        "52_week_low": prices.get(ticker, 100.0) * 0.8,
        "timestamp": datetime.now().isoformat()
    }


def generate_currency_rates() -> Dict[str, float]:
    """
    Generate fixed currency exchange rates.

    Returns:
        Dictionary of currency pair: rate
    """
    return {
        "USD_EUR": 0.92,
        "EUR_USD": 1.09,
        "USD_CZK": 22.5,
        "CZK_USD": 0.0444,
        "USD_GBP": 0.79,
        "GBP_USD": 1.27,
        "EUR_CZK": 24.5,
        "CZK_EUR": 0.0408
    }
