"""
Currency Service - Multi-currency support and FX conversion.
Handles currency conversion with caching.
"""

from typing import Optional, Dict
from datetime import datetime, timedelta
from loguru import logger

from config.settings import settings
from ..integrations.alpha_vantage import AlphaVantageClient
from ..data.models import CurrencyRate
from ..data.repositories import CurrencyRateRepository
from ..data.database import get_database
from ..utils.exceptions import CurrencyConversionError


class CurrencyService:
    """
    Service for currency conversion and exchange rate management.
    """

    # Fallback exchange rates (updated periodically)
    FALLBACK_RATES = {
        ('USD', 'EUR'): 0.85,
        ('USD', 'GBP'): 0.73,
        ('USD', 'CZK'): 22.50,
        ('EUR', 'USD'): 1.18,
        ('EUR', 'GBP'): 0.86,
        ('EUR', 'CZK'): 26.50,
        ('GBP', 'USD'): 1.37,
        ('GBP', 'EUR'): 1.16,
        ('GBP', 'CZK'): 30.80,
        ('CZK', 'USD'): 0.044,
        ('CZK', 'EUR'): 0.038,
        ('CZK', 'GBP'): 0.032,
    }

    def __init__(self, db=None, base_currency: Optional[str] = None):
        """
        Initialize currency service.

        Args:
            db: Database instance (optional)
            base_currency: Base currency code (optional, uses config default)
        """
        self.db = db or get_database()
        self.base_currency = base_currency or settings.base_currency
        self.alpha_vantage = AlphaVantageClient()

        logger.info(f"Currency service initialized (base: {self.base_currency})")

    def convert(
        self,
        amount: float,
        from_currency: str,
        to_currency: str,
        date: Optional[datetime] = None,
        use_cache: bool = True
    ) -> float:
        """
        Convert amount from one currency to another.

        Args:
            amount: Amount to convert
            from_currency: Source currency code
            to_currency: Target currency code
            date: Historical date for conversion (optional, uses current if None)
            use_cache: Whether to use cached rates

        Returns:
            Converted amount

        Raises:
            CurrencyConversionError: If conversion fails
        """
        # Same currency - no conversion needed
        if from_currency == to_currency:
            return amount

        logger.info(f"Converting {amount} {from_currency} to {to_currency}")

        try:
            rate = self.get_exchange_rate(from_currency, to_currency, date, use_cache)
            converted = amount * rate

            logger.success(f"Converted: {amount} {from_currency} = {converted:.2f} {to_currency} (rate: {rate})")
            return converted

        except Exception as e:
            logger.error(f"Currency conversion failed: {e}")
            raise CurrencyConversionError(f"Failed to convert {from_currency} to {to_currency}: {e}")

    def get_exchange_rate(
        self,
        from_currency: str,
        to_currency: str,
        date: Optional[datetime] = None,
        use_cache: bool = True
    ) -> float:
        """
        Get exchange rate between two currencies.

        Args:
            from_currency: Source currency code
            to_currency: Target currency code
            date: Historical date (optional)
            use_cache: Whether to use cached rates

        Returns:
            Exchange rate

        Raises:
            CurrencyConversionError: If rate cannot be fetched
        """
        # Same currency
        if from_currency == to_currency:
            return 1.0

        # Normalize currency codes
        from_currency = from_currency.upper()
        to_currency = to_currency.upper()

        # Check cache first
        if use_cache:
            cached_rate = self._get_from_cache(from_currency, to_currency, date)
            if cached_rate is not None:
                logger.info(f"Using cached rate: {from_currency}/{to_currency} = {cached_rate}")
                return cached_rate

        # Fetch from API (only for current rates, not historical)
        if not date or (datetime.utcnow() - date).days < 1:
            try:
                rate_data = self.alpha_vantage.get_exchange_rate(from_currency, to_currency)
                if rate_data:
                    rate = rate_data['exchange_rate']
                    self._save_to_cache(from_currency, to_currency, rate, datetime.utcnow())
                    return rate
            except Exception as e:
                logger.warning(f"Failed to fetch exchange rate from Alpha Vantage: {e}")

        # Fallback to hardcoded rates
        fallback_rate = self._get_fallback_rate(from_currency, to_currency)
        if fallback_rate:
            logger.warning(f"Using fallback rate for {from_currency}/{to_currency}")
            return fallback_rate

        raise CurrencyConversionError(
            f"Could not find exchange rate for {from_currency}/{to_currency}"
        )

    def normalize_to_base(
        self,
        amount: float,
        currency: str,
        date: Optional[datetime] = None
    ) -> float:
        """
        Normalize amount to base currency.

        Args:
            amount: Amount to normalize
            currency: Source currency
            date: Historical date (optional)

        Returns:
            Amount in base currency
        """
        return self.convert(amount, currency, self.base_currency, date)

    def convert_portfolio_values(
        self,
        values: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Convert multiple currency values to base currency.

        Args:
            values: Dictionary mapping currency to amount

        Returns:
            Dictionary with converted values
        """
        logger.info(f"Converting {len(values)} currency values to {self.base_currency}")

        converted = {}
        for currency, amount in values.items():
            try:
                converted[currency] = self.normalize_to_base(amount, currency)
            except Exception as e:
                logger.error(f"Failed to convert {currency}: {e}")
                converted[currency] = 0.0

        total = sum(converted.values())
        logger.info(f"Total portfolio value in {self.base_currency}: {total:.2f}")

        return converted

    def _get_from_cache(
        self,
        from_currency: str,
        to_currency: str,
        date: Optional[datetime]
    ) -> Optional[float]:
        """
        Get exchange rate from cache.

        Args:
            from_currency: Source currency
            to_currency: Target currency
            date: Date for historical rate (optional)

        Returns:
            Cached rate or None
        """
        with self.db.session_scope() as session:
            # For current rates, use recent cache (within 24 hours)
            if not date:
                cutoff_time = datetime.utcnow() - timedelta(hours=24)
                rate = CurrencyRateRepository.get_latest(
                    session,
                    from_currency,
                    to_currency,
                    cutoff_time
                )
                return rate.rate if rate else None

            # For historical rates, look for exact date
            rate = CurrencyRateRepository.get_by_date(
                session,
                from_currency,
                to_currency,
                date
            )
            return rate.rate if rate else None

    def _save_to_cache(
        self,
        from_currency: str,
        to_currency: str,
        rate: float,
        date: datetime
    ):
        """
        Save exchange rate to cache.

        Args:
            from_currency: Source currency
            to_currency: Target currency
            rate: Exchange rate
            date: Date of the rate
        """
        try:
            with self.db.session_scope() as session:
                CurrencyRateRepository.create(
                    session,
                    base_currency=from_currency,
                    target_currency=to_currency,
                    rate=rate,
                    date=date,
                    source='api'
                )
                logger.debug(f"Cached exchange rate: {from_currency}/{to_currency} = {rate}")
        except Exception as e:
            logger.warning(f"Failed to cache exchange rate: {e}")

    def _get_fallback_rate(self, from_currency: str, to_currency: str) -> Optional[float]:
        """
        Get fallback exchange rate from hardcoded values.

        Args:
            from_currency: Source currency
            to_currency: Target currency

        Returns:
            Fallback rate or None
        """
        # Try direct lookup
        rate = self.FALLBACK_RATES.get((from_currency, to_currency))
        if rate:
            return rate

        # Try inverse
        inverse_rate = self.FALLBACK_RATES.get((to_currency, from_currency))
        if inverse_rate:
            return 1.0 / inverse_rate

        # Try via USD as intermediary
        if from_currency != 'USD' and to_currency != 'USD':
            usd_rate_from = self.FALLBACK_RATES.get((from_currency, 'USD'))
            usd_rate_to = self.FALLBACK_RATES.get(('USD', to_currency))

            if usd_rate_from and usd_rate_to:
                return usd_rate_from * usd_rate_to

        return None

    def get_supported_currencies(self) -> list:
        """
        Get list of supported currency codes.

        Returns:
            List of currency codes
        """
        return ['USD', 'EUR', 'GBP', 'CZK']

    def update_fallback_rates(self):
        """
        Update fallback exchange rates from API.
        Should be called periodically to keep fallback rates fresh.
        """
        logger.info("Updating fallback exchange rates")

        currencies = self.get_supported_currencies()
        updated_count = 0

        for from_curr in currencies:
            for to_curr in currencies:
                if from_curr == to_curr:
                    continue

                try:
                    rate = self.get_exchange_rate(from_curr, to_curr, use_cache=False)
                    self.FALLBACK_RATES[(from_curr, to_curr)] = rate
                    updated_count += 1
                except Exception as e:
                    logger.warning(f"Failed to update rate {from_curr}/{to_curr}: {e}")

        logger.info(f"Updated {updated_count} fallback exchange rates")
