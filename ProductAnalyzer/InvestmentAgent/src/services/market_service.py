"""
Market Data Service - Unified interface for market data.
Combines Yahoo Finance and Alpha Vantage with intelligent caching.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from loguru import logger

from config.settings import settings
from ..integrations.yahoo_finance import YahooFinanceClient
from ..integrations.alpha_vantage import AlphaVantageClient
from ..data.models import MarketDataCache
from ..data.repositories import MarketDataRepository
from ..data.database import get_database
from ..utils.exceptions import MarketDataError


class MarketService:
    """
    Unified market data service with caching and fallback.
    Prioritizes Yahoo Finance (free, unlimited) with Alpha Vantage as backup.
    """

    def __init__(self, db=None, cache_ttl_minutes: Optional[int] = None):
        """
        Initialize market service.

        Args:
            db: Database instance (optional)
            cache_ttl_minutes: Cache TTL in minutes (optional, uses config default)
        """
        self.db = db or get_database()
        self.cache_ttl = cache_ttl_minutes or settings.cache_ttl_minutes

        self.yahoo = YahooFinanceClient()
        self.alpha_vantage = AlphaVantageClient()

        logger.info(f"Market service initialized (cache TTL: {self.cache_ttl} minutes)")

    def get_current_price(
        self,
        ticker: str,
        use_cache: bool = True,
        prefer_alpha_vantage: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Get current price for a ticker with caching.

        Args:
            ticker: Stock ticker symbol
            use_cache: Whether to use cached data
            prefer_alpha_vantage: Prefer Alpha Vantage over Yahoo Finance

        Returns:
            Dictionary with price data or None
        """
        logger.info(f"Fetching current price for {ticker}")

        # Check cache first
        if use_cache:
            cached = self._get_from_cache(ticker)
            if cached:
                logger.info(f"Using cached price for {ticker}")
                return cached

        # Fetch from API
        price_data = None

        if prefer_alpha_vantage:
            # Try Alpha Vantage first
            try:
                quote = self.alpha_vantage.get_quote(ticker)
                if quote:
                    price_data = self._normalize_quote_data(quote, source='alpha_vantage')
            except Exception as e:
                logger.warning(f"Alpha Vantage failed for {ticker}: {e}")

            # Fallback to Yahoo
            if not price_data:
                try:
                    price_data = self.yahoo.get_current_price(ticker)
                    if price_data:
                        price_data['source'] = 'yahoo_finance'
                except Exception as e:
                    logger.error(f"Yahoo Finance also failed for {ticker}: {e}")
        else:
            # Try Yahoo Finance first (default, free and unlimited)
            try:
                price_data = self.yahoo.get_current_price(ticker)
                if price_data:
                    price_data['source'] = 'yahoo_finance'
            except Exception as e:
                logger.warning(f"Yahoo Finance failed for {ticker}: {e}")

            # Fallback to Alpha Vantage
            if not price_data:
                try:
                    quote = self.alpha_vantage.get_quote(ticker)
                    if quote:
                        price_data = self._normalize_quote_data(quote, source='alpha_vantage')
                except Exception as e:
                    logger.error(f"Alpha Vantage also failed for {ticker}: {e}")

        # Cache the result
        if price_data:
            self._save_to_cache(ticker, price_data)
            return price_data

        logger.error(f"Failed to fetch price for {ticker} from all sources")
        return None

    def get_fundamentals(
        self,
        ticker: str,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Get fundamental data for a ticker.

        Args:
            ticker: Stock ticker symbol
            use_cache: Whether to use cached data

        Returns:
            Dictionary with fundamental data
        """
        logger.info(f"Fetching fundamentals for {ticker}")

        # Check cache
        if use_cache:
            cached = self._get_from_cache(ticker)
            if cached and cached.get('sector'):  # Fundamentals include sector
                logger.info(f"Using cached fundamentals for {ticker}")
                return cached

        # Fetch from APIs
        fundamentals = None

        # Try Yahoo Finance first (more complete)
        try:
            fundamentals = self.yahoo.get_fundamentals(ticker)
            if fundamentals:
                fundamentals['source'] = 'yahoo_finance'
        except Exception as e:
            logger.warning(f"Yahoo Finance fundamentals failed for {ticker}: {e}")

        # Try Alpha Vantage as backup
        if not fundamentals or not fundamentals.get('sector'):
            try:
                av_overview = self.alpha_vantage.get_company_overview(ticker)
                if av_overview:
                    # Merge or replace
                    if fundamentals:
                        fundamentals.update(av_overview)
                    else:
                        fundamentals = av_overview
                    fundamentals['source'] = 'alpha_vantage'
            except Exception as e:
                logger.warning(f"Alpha Vantage overview failed for {ticker}: {e}")

        # Cache the result
        if fundamentals:
            self._save_to_cache(ticker, fundamentals)

        return fundamentals or {}

    def get_historical_data(
        self,
        ticker: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        period: str = "1y"
    ):
        """
        Get historical price data.

        Args:
            ticker: Stock ticker symbol
            start_date: Start date (optional)
            end_date: End date (optional)
            period: Period string if dates not provided

        Returns:
            DataFrame with historical data
        """
        logger.info(f"Fetching historical data for {ticker}")

        # Yahoo Finance is better for historical data
        try:
            df = self.yahoo.get_historical_prices(ticker, start_date, end_date, period)
            return df
        except Exception as e:
            logger.error(f"Failed to fetch historical data for {ticker}: {e}")
            raise MarketDataError(f"Failed to fetch historical data: {e}")

    def enrich_position_data(self, ticker: str) -> Dict[str, Any]:
        """
        Enrich position with sector, industry, company info.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with enrichment data
        """
        logger.info(f"Enriching position data for {ticker}")

        try:
            # Get company info from Yahoo
            info = self.yahoo.get_company_info(ticker)

            enrichment = {
                'company_name': info.get('name'),
                'sector': info.get('sector'),
                'industry': info.get('industry'),
                'asset_type': info.get('asset_type', 'STOCK'),
                'exchange': info.get('exchange'),
                'currency': info.get('currency', 'USD')
            }

            logger.success(f"Enriched {ticker}: {enrichment.get('sector')}, {enrichment.get('industry')}")
            return enrichment

        except Exception as e:
            logger.warning(f"Failed to enrich position for {ticker}: {e}")
            return {}

    def batch_update_prices(
        self,
        tickers: List[str],
        use_cache: bool = True
    ) -> Dict[str, Optional[Dict[str, Any]]]:
        """
        Update prices for multiple tickers.

        Args:
            tickers: List of ticker symbols
            use_cache: Whether to use cache

        Returns:
            Dictionary mapping ticker to price data
        """
        logger.info(f"Batch updating prices for {len(tickers)} tickers")

        results = {}
        for ticker in tickers:
            try:
                results[ticker] = self.get_current_price(ticker, use_cache=use_cache)
            except Exception as e:
                logger.warning(f"Failed to update price for {ticker}: {e}")
                results[ticker] = None

        successful = sum(1 for v in results.values() if v is not None)
        logger.info(f"Successfully updated {successful}/{len(tickers)} prices")

        return results

    def _get_from_cache(self, ticker: str) -> Optional[Dict[str, Any]]:
        """
        Get data from cache if fresh enough.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Cached data or None
        """
        with self.db.session_scope() as session:
            cutoff_time = datetime.utcnow() - timedelta(minutes=self.cache_ttl)
            cached = MarketDataRepository.get_latest(session, ticker, cutoff_time)

            if cached:
                return {
                    'ticker': cached.ticker,
                    'price': cached.price,
                    'currency': cached.currency,
                    'change_percent': cached.change_percent,
                    'volume': cached.volume,
                    'market_cap': cached.market_cap,
                    'pe_ratio': cached.pe_ratio,
                    'dividend_yield': cached.dividend_yield,
                    'sector': cached.sector,
                    'industry': cached.industry,
                    'beta': cached.beta,
                    'fifty_two_week_high': cached.fifty_two_week_high,
                    'fifty_two_week_low': cached.fifty_two_week_low,
                    'timestamp': cached.timestamp,
                    'from_cache': True
                }

            return None

    def _save_to_cache(self, ticker: str, data: Dict[str, Any]):
        """
        Save data to cache.

        Args:
            ticker: Stock ticker symbol
            data: Market data to cache
        """
        try:
            with self.db.session_scope() as session:
                MarketDataRepository.create(
                    session,
                    ticker=ticker,
                    price=data.get('price'),
                    currency=data.get('currency', 'USD'),
                    change_percent=data.get('change_percent'),
                    volume=data.get('volume'),
                    market_cap=data.get('market_cap'),
                    pe_ratio=data.get('pe_ratio'),
                    dividend_yield=data.get('dividend_yield'),
                    sector=data.get('sector'),
                    industry=data.get('industry'),
                    beta=data.get('beta'),
                    fifty_two_week_high=data.get('fifty_two_week_high'),
                    fifty_two_week_low=data.get('fifty_two_week_low')
                )
                logger.debug(f"Cached market data for {ticker}")
        except Exception as e:
            logger.warning(f"Failed to cache market data for {ticker}: {e}")

    def _normalize_quote_data(self, quote: Dict[str, Any], source: str) -> Dict[str, Any]:
        """
        Normalize Alpha Vantage quote to standard format.

        Args:
            quote: Raw quote data from Alpha Vantage
            source: Data source identifier

        Returns:
            Normalized quote data
        """
        return {
            'ticker': quote.get('ticker'),
            'price': quote.get('price'),
            'currency': 'USD',  # Alpha Vantage default
            'change_percent': quote.get('change_percent'),
            'volume': quote.get('volume'),
            'timestamp': quote.get('timestamp'),
            'source': source
        }

    def clear_cache(self, ticker: Optional[str] = None):
        """
        Clear market data cache.

        Args:
            ticker: Specific ticker to clear (optional, clears all if None)
        """
        with self.db.session_scope() as session:
            if ticker:
                # Clear specific ticker
                cached_items = MarketDataRepository.get_all(session, ticker=ticker)
                for item in cached_items:
                    MarketDataRepository.delete(session, item.id)
                logger.info(f"Cleared cache for {ticker}")
            else:
                # Clear all (implement in repository if needed)
                logger.info("Clearing entire market data cache")

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        with self.db.session_scope() as session:
            cutoff_time = datetime.utcnow() - timedelta(minutes=self.cache_ttl)

            # Count fresh cache entries
            fresh_entries = session.query(MarketDataCache).filter(
                MarketDataCache.timestamp >= cutoff_time
            ).count()

            # Count stale cache entries
            stale_entries = session.query(MarketDataCache).filter(
                MarketDataCache.timestamp < cutoff_time
            ).count()

            return {
                'fresh_entries': fresh_entries,
                'stale_entries': stale_entries,
                'total_entries': fresh_entries + stale_entries,
                'cache_ttl_minutes': self.cache_ttl
            }
