"""
Yahoo Finance API integration.
Provides historical price data, dividends, and market data using yfinance library.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import yfinance as yf
import pandas as pd
from loguru import logger

from ..utils.exceptions import YahooFinanceError, MarketDataError


class YahooFinanceClient:
    """
    Client for Yahoo Finance API using yfinance library.
    Provides historical data, real-time quotes, and fundamentals.
    """

    def __init__(self):
        """Initialize Yahoo Finance client."""
        logger.info("Yahoo Finance client initialized")

    def get_current_price(self, ticker: str) -> Optional[Dict[str, Any]]:
        """
        Get current price and basic info for a ticker.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with current price info or None

        Raises:
            YahooFinanceError: If API call fails
        """
        try:
            logger.info(f"Fetching current price for {ticker} from Yahoo Finance")

            stock = yf.Ticker(ticker)
            info = stock.info

            if not info or 'regularMarketPrice' not in info:
                logger.warning(f"No price data available for {ticker}")
                return None

            result = {
                'ticker': ticker,
                'price': info.get('regularMarketPrice') or info.get('currentPrice'),
                'currency': info.get('currency', 'USD'),
                'change_percent': info.get('regularMarketChangePercent'),
                'volume': info.get('regularMarketVolume'),
                'market_cap': info.get('marketCap'),
                'pe_ratio': info.get('trailingPE'),
                'dividend_yield': info.get('dividendYield'),
                'beta': info.get('beta'),
                'fifty_two_week_high': info.get('fiftyTwoWeekHigh'),
                'fifty_two_week_low': info.get('fiftyTwoWeekLow'),
                'sector': info.get('sector'),
                'industry': info.get('industry'),
                'timestamp': datetime.utcnow()
            }

            logger.success(f"Retrieved price for {ticker}: {result['price']} {result['currency']}")
            return result

        except Exception as e:
            logger.error(f"Failed to fetch price for {ticker}: {e}")
            raise YahooFinanceError(f"Failed to fetch price for {ticker}: {e}")

    def get_historical_prices(
        self,
        ticker: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        period: str = "1y"
    ) -> pd.DataFrame:
        """
        Get historical price data.

        Args:
            ticker: Stock ticker symbol
            start_date: Start date (optional)
            end_date: End date (optional)
            period: Period string if dates not provided (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)

        Returns:
            DataFrame with OHLCV data

        Raises:
            YahooFinanceError: If API call fails
        """
        try:
            logger.info(f"Fetching historical data for {ticker}: period={period}")

            stock = yf.Ticker(ticker)

            if start_date and end_date:
                df = stock.history(start=start_date, end=end_date)
            else:
                df = stock.history(period=period)

            if df.empty:
                logger.warning(f"No historical data available for {ticker}")
                return df

            # Reset index to have Date as a column
            df = df.reset_index()

            logger.success(f"Retrieved {len(df)} historical records for {ticker}")
            return df

        except Exception as e:
            logger.error(f"Failed to fetch historical data for {ticker}: {e}")
            raise YahooFinanceError(f"Failed to fetch historical data for {ticker}: {e}")

    def get_dividends(
        self,
        ticker: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Get dividend history.

        Args:
            ticker: Stock ticker symbol
            start_date: Start date (optional)
            end_date: End date (optional)

        Returns:
            DataFrame with dividend data

        Raises:
            YahooFinanceError: If API call fails
        """
        try:
            logger.info(f"Fetching dividend data for {ticker}")

            stock = yf.Ticker(ticker)
            dividends = stock.dividends

            if dividends.empty:
                logger.info(f"No dividend data available for {ticker}")
                return pd.DataFrame()

            # Filter by date range if provided
            if start_date:
                dividends = dividends[dividends.index >= start_date]
            if end_date:
                dividends = dividends[dividends.index <= end_date]

            df = dividends.reset_index()
            df.columns = ['Date', 'Dividend']

            logger.success(f"Retrieved {len(df)} dividend records for {ticker}")
            return df

        except Exception as e:
            logger.error(f"Failed to fetch dividends for {ticker}: {e}")
            raise YahooFinanceError(f"Failed to fetch dividends for {ticker}: {e}")

    def get_fundamentals(self, ticker: str) -> Dict[str, Any]:
        """
        Get fundamental data for a ticker.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with fundamental data

        Raises:
            YahooFinanceError: If API call fails
        """
        try:
            logger.info(f"Fetching fundamentals for {ticker}")

            stock = yf.Ticker(ticker)
            info = stock.info

            if not info:
                logger.warning(f"No fundamental data available for {ticker}")
                return {}

            fundamentals = {
                'ticker': ticker,
                'company_name': info.get('longName') or info.get('shortName'),
                'sector': info.get('sector'),
                'industry': info.get('industry'),
                'market_cap': info.get('marketCap'),
                'enterprise_value': info.get('enterpriseValue'),
                'pe_ratio': info.get('trailingPE'),
                'forward_pe': info.get('forwardPE'),
                'peg_ratio': info.get('pegRatio'),
                'price_to_book': info.get('priceToBook'),
                'price_to_sales': info.get('priceToSalesTrailing12Months'),
                'profit_margin': info.get('profitMargins'),
                'operating_margin': info.get('operatingMargins'),
                'roe': info.get('returnOnEquity'),
                'roa': info.get('returnOnAssets'),
                'revenue': info.get('totalRevenue'),
                'revenue_per_share': info.get('revenuePerShare'),
                'earnings_per_share': info.get('trailingEps'),
                'dividend_yield': info.get('dividendYield'),
                'payout_ratio': info.get('payoutRatio'),
                'beta': info.get('beta'),
                'fifty_two_week_high': info.get('fiftyTwoWeekHigh'),
                'fifty_two_week_low': info.get('fiftyTwoWeekLow'),
                'fifty_day_avg': info.get('fiftyDayAverage'),
                'two_hundred_day_avg': info.get('twoHundredDayAverage'),
                'shares_outstanding': info.get('sharesOutstanding'),
                'float_shares': info.get('floatShares'),
                'held_percent_insiders': info.get('heldPercentInsiders'),
                'held_percent_institutions': info.get('heldPercentInstitutions'),
                'short_ratio': info.get('shortRatio'),
                'book_value': info.get('bookValue'),
                'current_ratio': info.get('currentRatio'),
                'debt_to_equity': info.get('debtToEquity'),
                'free_cashflow': info.get('freeCashflow'),
                'operating_cashflow': info.get('operatingCashflow'),
                'exchange': info.get('exchange'),
                'quote_type': info.get('quoteType'),  # EQUITY, ETF, etc.
                'website': info.get('website'),
                'description': info.get('longBusinessSummary'),
                'timestamp': datetime.utcnow()
            }

            logger.success(f"Retrieved fundamentals for {ticker}")
            return fundamentals

        except Exception as e:
            logger.error(f"Failed to fetch fundamentals for {ticker}: {e}")
            raise YahooFinanceError(f"Failed to fetch fundamentals for {ticker}: {e}")

    def get_company_info(self, ticker: str) -> Dict[str, Any]:
        """
        Get basic company information.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with company info

        Raises:
            YahooFinanceError: If API call fails
        """
        try:
            logger.info(f"Fetching company info for {ticker}")

            stock = yf.Ticker(ticker)
            info = stock.info

            if not info:
                logger.warning(f"No company info available for {ticker}")
                return {}

            company_info = {
                'ticker': ticker,
                'name': info.get('longName') or info.get('shortName'),
                'sector': info.get('sector'),
                'industry': info.get('industry'),
                'exchange': info.get('exchange'),
                'asset_type': info.get('quoteType'),  # EQUITY, ETF, FUND
                'currency': info.get('currency', 'USD'),
                'country': info.get('country'),
                'website': info.get('website'),
                'description': info.get('longBusinessSummary'),
                'employees': info.get('fullTimeEmployees'),
                'timestamp': datetime.utcnow()
            }

            logger.success(f"Retrieved company info for {ticker}")
            return company_info

        except Exception as e:
            logger.error(f"Failed to fetch company info for {ticker}: {e}")
            raise YahooFinanceError(f"Failed to fetch company info for {ticker}: {e}")

    def get_market_index(
        self,
        index: str = "^GSPC",  # S&P 500
        period: str = "1y"
    ) -> pd.DataFrame:
        """
        Get market index data for benchmarking.

        Args:
            index: Index ticker (^GSPC=S&P500, ^DJI=Dow Jones, ^IXIC=NASDAQ, ^FTSE=FTSE100)
            period: Time period

        Returns:
            DataFrame with index data

        Raises:
            YahooFinanceError: If API call fails
        """
        try:
            logger.info(f"Fetching market index data for {index}")

            stock = yf.Ticker(index)
            df = stock.history(period=period)

            if df.empty:
                logger.warning(f"No data available for index {index}")
                return df

            df = df.reset_index()

            logger.success(f"Retrieved {len(df)} records for index {index}")
            return df

        except Exception as e:
            logger.error(f"Failed to fetch index data for {index}: {e}")
            raise YahooFinanceError(f"Failed to fetch index data for {index}: {e}")

    def batch_get_prices(self, tickers: List[str]) -> Dict[str, Optional[Dict[str, Any]]]:
        """
        Get current prices for multiple tickers.

        Args:
            tickers: List of ticker symbols

        Returns:
            Dictionary mapping ticker to price data
        """
        logger.info(f"Batch fetching prices for {len(tickers)} tickers")

        results = {}
        for ticker in tickers:
            try:
                results[ticker] = self.get_current_price(ticker)
            except Exception as e:
                logger.warning(f"Failed to fetch price for {ticker}: {e}")
                results[ticker] = None

        successful = sum(1 for v in results.values() if v is not None)
        logger.info(f"Successfully fetched {successful}/{len(tickers)} prices")

        return results

    def search_ticker(self, query: str) -> List[Dict[str, Any]]:
        """
        Search for tickers by name or symbol.
        Note: yfinance doesn't have native search, so this is a basic implementation.

        Args:
            query: Search query

        Returns:
            List of matching tickers (limited functionality)
        """
        logger.info(f"Searching for ticker: {query}")

        # yfinance doesn't support search directly
        # We can try to get info for the query as a ticker
        try:
            stock = yf.Ticker(query.upper())
            info = stock.info

            if info and info.get('symbol'):
                return [{
                    'symbol': info.get('symbol'),
                    'name': info.get('longName') or info.get('shortName'),
                    'exchange': info.get('exchange'),
                    'type': info.get('quoteType')
                }]
        except Exception:
            pass

        logger.warning(f"No results found for query: {query}")
        return []
