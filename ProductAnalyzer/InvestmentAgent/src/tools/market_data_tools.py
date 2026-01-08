"""
Market Data Tools - LangChain tools for fetching market information.
These tools allow the agent to access real-time market data and news.
"""

from typing import Optional
from langchain_core.tools import tool
from loguru import logger

from ..services.market_service import MarketService


# Initialize service
_market_service = MarketService()


@tool
def fetch_stock_price_tool(ticker: str, exchange: Optional[str] = None) -> str:
    """
    Fetch current stock price and basic information for a ticker.

    Args:
        ticker: Stock ticker symbol (e.g., 'AAPL', 'MSFT', 'TSLA')
        exchange: Stock exchange code (optional, e.g., 'NASDAQ', 'NYSE')

    Returns:
        Current stock price, day change, volume, and other key metrics

    Examples:
        - fetch_stock_price_tool('AAPL')
        - fetch_stock_price_tool('GOOGL', 'NASDAQ')
    """
    try:
        logger.info(f"Tool: Fetching stock price for {ticker}")

        price_data = _market_service.get_stock_price(ticker, exchange)

        if not price_data:
            return f" Could not fetch price data for {ticker}. Ticker may be invalid or market data unavailable."

        result = f"📊 {ticker} Stock Price:\n\n"
        result += f"Current Price: ${price_data['current_price']:.2f}\n"

        if 'previous_close' in price_data and price_data['previous_close']:
            prev_close = price_data['previous_close']
            change = price_data['current_price'] - prev_close
            change_pct = (change / prev_close * 100) if prev_close > 0 else 0
            result += f"Previous Close: ${prev_close:.2f}\n"
            result += f"Change: ${change:.2f} ({change_pct:+.2f}%)\n"

        if 'day_high' in price_data and price_data['day_high']:
            result += f"Day High: ${price_data['day_high']:.2f}\n"
        if 'day_low' in price_data and price_data['day_low']:
            result += f"Day Low: ${price_data['day_low']:.2f}\n"
        if 'volume' in price_data and price_data['volume']:
            result += f"Volume: {price_data['volume']:,}\n"

        if 'currency' in price_data:
            result += f"Currency: {price_data['currency']}\n"
        if 'exchange' in price_data:
            result += f"Exchange: {price_data['exchange']}\n"

        result += f"\nLast Updated: {price_data['timestamp']}\n"

        return result

    except Exception as e:
        logger.error(f"Error fetching stock price: {e}")
        return f" Error fetching stock price for {ticker}: {str(e)}"


@tool
def fetch_market_news_tool(ticker: Optional[str] = None, limit: int = 5) -> str:
    """
    Fetch recent market news articles.

    Args:
        ticker: Stock ticker symbol to filter news (optional). If not provided, returns general market news.
        limit: Maximum number of news articles to return (default: 5, max: 10)

    Returns:
        List of recent news articles with headlines, summaries, and sources

    Examples:
        - General market news: fetch_market_news_tool()
        - Ticker-specific news: fetch_market_news_tool('AAPL', limit=3)
    """
    try:
        logger.info(f"Tool: Fetching market news (ticker={ticker}, limit={limit})")

        # Limit to max 10
        limit = min(limit, 10)

        news = _market_service.get_market_news(ticker, limit=limit)

        if not news:
            if ticker:
                return f"No recent news found for {ticker}."
            else:
                return "No recent market news available."

        result = f"📰 Recent {'Market' if not ticker else ticker} News ({len(news)} articles):\n\n"

        for i, article in enumerate(news, 1):
            result += f"{i}. {article['title']}\n"
            if 'summary' in article and article['summary']:
                # Limit summary to 200 chars
                summary = article['summary'][:200]
                if len(article['summary']) > 200:
                    summary += "..."
                result += f"   {summary}\n"
            if 'source' in article:
                result += f"   Source: {article['source']}"
            if 'published_date' in article:
                result += f" | {article['published_date']}"
            result += "\n\n"

        return result

    except Exception as e:
        logger.error(f"Error fetching market news: {e}")
        return f" Error fetching market news: {str(e)}"


@tool
def fetch_stock_fundamentals_tool(ticker: str) -> str:
    """
    Fetch fundamental data for a stock (company info, financials, valuation).

    Args:
        ticker: Stock ticker symbol (e.g., 'AAPL', 'MSFT')

    Returns:
        Company fundamentals including:
        - Company name and description
        - Sector and industry
        - Market cap
        - Key financial metrics (P/E ratio, EPS, dividend yield, etc.)

    Example:
        - fetch_stock_fundamentals_tool('AAPL')
    """
    try:
        logger.info(f"Tool: Fetching fundamentals for {ticker}")

        fundamentals = _market_service.get_stock_fundamentals(ticker)

        if not fundamentals:
            return f" Could not fetch fundamentals for {ticker}. Ticker may be invalid."

        result = f"🏢 {ticker} Fundamentals:\n\n"

        if 'company_name' in fundamentals:
            result += f"Company: {fundamentals['company_name']}\n"
        if 'sector' in fundamentals:
            result += f"Sector: {fundamentals['sector']}\n"
        if 'industry' in fundamentals:
            result += f"Industry: {fundamentals['industry']}\n"

        result += "\nKey Metrics:\n"

        if 'market_cap' in fundamentals and fundamentals['market_cap']:
            # Format market cap in billions/millions
            market_cap = fundamentals['market_cap']
            if market_cap >= 1_000_000_000:
                result += f"  Market Cap: ${market_cap / 1_000_000_000:.2f}B\n"
            else:
                result += f"  Market Cap: ${market_cap / 1_000_000:.2f}M\n"

        if 'pe_ratio' in fundamentals and fundamentals['pe_ratio']:
            result += f"  P/E Ratio: {fundamentals['pe_ratio']:.2f}\n"
        if 'eps' in fundamentals and fundamentals['eps']:
            result += f"  EPS: ${fundamentals['eps']:.2f}\n"
        if 'dividend_yield' in fundamentals and fundamentals['dividend_yield']:
            result += f"  Dividend Yield: {fundamentals['dividend_yield']:.2f}%\n"
        if 'beta' in fundamentals and fundamentals['beta']:
            result += f"  Beta: {fundamentals['beta']:.2f}\n"

        if '52_week_high' in fundamentals and fundamentals['52_week_high']:
            result += f"  52-Week High: ${fundamentals['52_week_high']:.2f}\n"
        if '52_week_low' in fundamentals and fundamentals['52_week_low']:
            result += f"  52-Week Low: ${fundamentals['52_week_low']:.2f}\n"

        if 'description' in fundamentals and fundamentals['description']:
            # Limit description to 300 chars
            desc = fundamentals['description'][:300]
            if len(fundamentals['description']) > 300:
                desc += "..."
            result += f"\nAbout:\n{desc}\n"

        return result

    except Exception as e:
        logger.error(f"Error fetching fundamentals: {e}")
        return f" Error fetching fundamentals for {ticker}: {str(e)}"


# Export all tools as a list
MARKET_DATA_TOOLS = [
    fetch_stock_price_tool,
    fetch_market_news_tool,
    fetch_stock_fundamentals_tool
]
