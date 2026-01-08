"""
Alpha Vantage API integration.
Provides real-time stock data, fundamentals, and market data.
"""

from typing import Optional, Dict, Any
from datetime import datetime
import requests
from alpha_vantage.timeseries import TimeSeries
from alpha_vantage.fundamentaldata import FundamentalData
from loguru import logger

from config.settings import settings
from ..utils.exceptions import AlphaVantageError, MarketDataError


class AlphaVantageClient:
    """
    Client for Alpha Vantage API.
    Provides real-time quotes and fundamental data.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Alpha Vantage client.

        Args:
            api_key: API key (optional, will use config if not provided)
        """
        self.api_key = api_key or settings.ALPHA_VANTAGE_API_KEY

        if not self.api_key:
            logger.warning("Alpha Vantage API key not configured")
        else:
            logger.info("Alpha Vantage client initialized")

        self.ts = TimeSeries(key=self.api_key, output_format='json') if self.api_key else None
        self.fd = FundamentalData(key=self.api_key, output_format='json') if self.api_key else None
        self.base_url = "https://www.alphavantage.co/query"

    def _check_api_key(self):
        """Check if API key is configured."""
        if not self.api_key:
            raise AlphaVantageError("Alpha Vantage API key not configured")

    def get_quote(self, ticker: str) -> Optional[Dict[str, Any]]:
        """
        Get real-time quote for a ticker.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with quote data or None

        Raises:
            AlphaVantageError: If API call fails
        """
        self._check_api_key()

        try:
            logger.info(f"Fetching quote for {ticker} from Alpha Vantage")

            params = {
                'function': 'GLOBAL_QUOTE',
                'symbol': ticker,
                'apikey': self.api_key
            }

            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()

            if 'Global Quote' not in data or not data['Global Quote']:
                logger.warning(f"No quote data available for {ticker}")
                return None

            quote = data['Global Quote']

            result = {
                'ticker': ticker,
                'price': float(quote.get('05. price', 0)),
                'change': float(quote.get('09. change', 0)),
                'change_percent': quote.get('10. change percent', '0%').strip('%'),
                'volume': int(quote.get('06. volume', 0)),
                'latest_trading_day': quote.get('07. latest trading day'),
                'previous_close': float(quote.get('08. previous close', 0)),
                'open': float(quote.get('02. open', 0)),
                'high': float(quote.get('03. high', 0)),
                'low': float(quote.get('04. low', 0)),
                'timestamp': datetime.utcnow()
            }

            logger.success(f"Retrieved quote for {ticker}: {result['price']}")
            return result

        except requests.RequestException as e:
            logger.error(f"Failed to fetch quote for {ticker}: {e}")
            raise AlphaVantageError(f"Failed to fetch quote for {ticker}: {e}")
        except Exception as e:
            logger.error(f"Error processing quote for {ticker}: {e}")
            raise AlphaVantageError(f"Error processing quote for {ticker}: {e}")

    def get_company_overview(self, ticker: str) -> Dict[str, Any]:
        """
        Get company overview and fundamentals.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with company overview data

        Raises:
            AlphaVantageError: If API call fails
        """
        self._check_api_key()

        try:
            logger.info(f"Fetching company overview for {ticker}")

            params = {
                'function': 'OVERVIEW',
                'symbol': ticker,
                'apikey': self.api_key
            }

            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()

            if not data or 'Symbol' not in data:
                logger.warning(f"No company overview available for {ticker}")
                return {}

            overview = {
                'ticker': ticker,
                'name': data.get('Name'),
                'description': data.get('Description'),
                'exchange': data.get('Exchange'),
                'currency': data.get('Currency'),
                'country': data.get('Country'),
                'sector': data.get('Sector'),
                'industry': data.get('Industry'),
                'market_cap': int(data.get('MarketCapitalization', 0)) if data.get('MarketCapitalization') else None,
                'pe_ratio': float(data.get('PERatio', 0)) if data.get('PERatio') and data.get('PERatio') != 'None' else None,
                'peg_ratio': float(data.get('PEGRatio', 0)) if data.get('PEGRatio') and data.get('PEGRatio') != 'None' else None,
                'book_value': float(data.get('BookValue', 0)) if data.get('BookValue') else None,
                'dividend_per_share': float(data.get('DividendPerShare', 0)) if data.get('DividendPerShare') else None,
                'dividend_yield': float(data.get('DividendYield', 0)) if data.get('DividendYield') else None,
                'eps': float(data.get('EPS', 0)) if data.get('EPS') else None,
                'revenue_ttm': int(data.get('RevenueTTM', 0)) if data.get('RevenueTTM') else None,
                'profit_margin': float(data.get('ProfitMargin', 0)) if data.get('ProfitMargin') else None,
                'operating_margin': float(data.get('OperatingMarginTTM', 0)) if data.get('OperatingMarginTTM') else None,
                'roe': float(data.get('ReturnOnEquityTTM', 0)) if data.get('ReturnOnEquityTTM') else None,
                'roa': float(data.get('ReturnOnAssetsTTM', 0)) if data.get('ReturnOnAssetsTTM') else None,
                'beta': float(data.get('Beta', 0)) if data.get('Beta') else None,
                'fifty_two_week_high': float(data.get('52WeekHigh', 0)) if data.get('52WeekHigh') else None,
                'fifty_two_week_low': float(data.get('52WeekLow', 0)) if data.get('52WeekLow') else None,
                'fifty_day_ma': float(data.get('50DayMovingAverage', 0)) if data.get('50DayMovingAverage') else None,
                'two_hundred_day_ma': float(data.get('200DayMovingAverage', 0)) if data.get('200DayMovingAverage') else None,
                'shares_outstanding': int(data.get('SharesOutstanding', 0)) if data.get('SharesOutstanding') else None,
                'analyst_target_price': float(data.get('AnalystTargetPrice', 0)) if data.get('AnalystTargetPrice') else None,
                'timestamp': datetime.utcnow()
            }

            logger.success(f"Retrieved company overview for {ticker}")
            return overview

        except requests.RequestException as e:
            logger.error(f"Failed to fetch company overview for {ticker}: {e}")
            raise AlphaVantageError(f"Failed to fetch company overview for {ticker}: {e}")
        except Exception as e:
            logger.error(f"Error processing company overview for {ticker}: {e}")
            raise AlphaVantageError(f"Error processing company overview for {ticker}: {e}")

    def get_intraday_data(
        self,
        ticker: str,
        interval: str = '5min'
    ) -> Dict[str, Any]:
        """
        Get intraday price data.

        Args:
            ticker: Stock ticker symbol
            interval: Time interval (1min, 5min, 15min, 30min, 60min)

        Returns:
            Dictionary with intraday data

        Raises:
            AlphaVantageError: If API call fails
        """
        self._check_api_key()

        try:
            logger.info(f"Fetching intraday data for {ticker} ({interval})")

            data, meta_data = self.ts.get_intraday(
                symbol=ticker,
                interval=interval,
                outputsize='compact'
            )

            logger.success(f"Retrieved intraday data for {ticker}")
            return {
                'data': data,
                'meta_data': meta_data,
                'timestamp': datetime.utcnow()
            }

        except Exception as e:
            logger.error(f"Failed to fetch intraday data for {ticker}: {e}")
            raise AlphaVantageError(f"Failed to fetch intraday data for {ticker}: {e}")

    def get_exchange_rate(
        self,
        from_currency: str,
        to_currency: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get currency exchange rate.

        Args:
            from_currency: Source currency code (e.g., 'USD')
            to_currency: Target currency code (e.g., 'EUR')

        Returns:
            Dictionary with exchange rate data

        Raises:
            AlphaVantageError: If API call fails
        """
        self._check_api_key()

        try:
            logger.info(f"Fetching exchange rate: {from_currency}/{to_currency}")

            params = {
                'function': 'CURRENCY_EXCHANGE_RATE',
                'from_currency': from_currency,
                'to_currency': to_currency,
                'apikey': self.api_key
            }

            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()

            if 'Realtime Currency Exchange Rate' not in data:
                logger.warning(f"No exchange rate data for {from_currency}/{to_currency}")
                return None

            rate_data = data['Realtime Currency Exchange Rate']

            result = {
                'from_currency': from_currency,
                'to_currency': to_currency,
                'exchange_rate': float(rate_data.get('5. Exchange Rate', 0)),
                'last_refreshed': rate_data.get('6. Last Refreshed'),
                'bid_price': float(rate_data.get('8. Bid Price', 0)),
                'ask_price': float(rate_data.get('9. Ask Price', 0)),
                'timestamp': datetime.utcnow()
            }

            logger.success(f"Retrieved exchange rate: {from_currency}/{to_currency} = {result['exchange_rate']}")
            return result

        except requests.RequestException as e:
            logger.error(f"Failed to fetch exchange rate: {e}")
            raise AlphaVantageError(f"Failed to fetch exchange rate: {e}")
        except Exception as e:
            logger.error(f"Error processing exchange rate: {e}")
            raise AlphaVantageError(f"Error processing exchange rate: {e}")

    def search_symbol(self, query: str) -> list:
        """
        Search for symbols by keyword.

        Args:
            query: Search keyword

        Returns:
            List of matching symbols

        Raises:
            AlphaVantageError: If API call fails
        """
        self._check_api_key()

        try:
            logger.info(f"Searching symbols for: {query}")

            params = {
                'function': 'SYMBOL_SEARCH',
                'keywords': query,
                'apikey': self.api_key
            }

            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()

            if 'bestMatches' not in data:
                logger.info(f"No matches found for: {query}")
                return []

            matches = [
                {
                    'symbol': match.get('1. symbol'),
                    'name': match.get('2. name'),
                    'type': match.get('3. type'),
                    'region': match.get('4. region'),
                    'market_open': match.get('5. marketOpen'),
                    'market_close': match.get('6. marketClose'),
                    'timezone': match.get('7. timezone'),
                    'currency': match.get('8. currency'),
                    'match_score': float(match.get('9. matchScore', 0))
                }
                for match in data['bestMatches']
            ]

            logger.success(f"Found {len(matches)} matches for: {query}")
            return matches

        except requests.RequestException as e:
            logger.error(f"Failed to search symbols: {e}")
            raise AlphaVantageError(f"Failed to search symbols: {e}")
        except Exception as e:
            logger.error(f"Error processing symbol search: {e}")
            raise AlphaVantageError(f"Error processing symbol search: {e}")
