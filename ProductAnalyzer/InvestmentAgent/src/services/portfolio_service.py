"""
Portfolio Service - Portfolio aggregation, valuation, and P&L calculations.
This is a CRITICAL service that ties together transactions, positions, and market data.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from loguru import logger

from config.settings import settings
from ..data.models import Position, Transaction
from ..data.repositories import PositionRepository, TransactionRepository
from ..data.database import get_database
from ..services.market_service import MarketService
from ..services.currency_service import CurrencyService
from ..utils.exceptions import PortfolioError


class PortfolioService:
    """
    Service for portfolio management and analysis.
    Handles position aggregation, valuation, and P&L calculations.
    """

    def __init__(
        self,
        db=None,
        market_service: Optional[MarketService] = None,
        currency_service: Optional[CurrencyService] = None
    ):
        """
        Initialize portfolio service.

        Args:
            db: Database instance (optional)
            market_service: Market service instance (optional)
            currency_service: Currency service instance (optional)
        """
        self.db = db or get_database()
        self.market_service = market_service or MarketService(db=self.db)
        self.currency_service = currency_service or CurrencyService(db=self.db)

        logger.info("Portfolio service initialized")

    def get_all_positions(self) -> List[Dict[str, Any]]:
        """
        Get all current positions as dictionaries (not ORM objects).

        Returns:
            List of position dictionaries
        """
        with self.db.session_scope() as session:
            positions = PositionRepository.get_all(session)
            logger.info(f"Retrieved {len(positions)} positions")

            # Convert ORM objects to dicts to avoid session issues
            position_dicts = []
            for p in positions:
                position_dicts.append({
                    'id': p.id,
                    'ticker': p.ticker,
                    'quantity': p.quantity,
                    'avg_cost_basis': p.avg_cost_basis,
                    'total_cost': p.total_cost,
                    'currency': p.currency,
                    'exchange': p.exchange,
                    'sector': p.sector,
                    'industry': p.industry,
                    'asset_type': p.asset_type,
                    'company_name': p.company_name
                })
            return position_dicts

    def get_position_by_ticker(self, ticker: str) -> Optional[Position]:
        """
        Get position for specific ticker.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Position object or None
        """
        with self.db.session_scope() as session:
            return PositionRepository.get_by_ticker(session, ticker)

    def calculate_position_value(
        self,
        position: Dict[str, Any],
        current_price: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Calculate current value and P&L for a position.

        Args:
            position: Position dictionary
            current_price: Current price (optional, will fetch if not provided)

        Returns:
            Dictionary with value calculations
        """
        ticker = position['ticker']
        logger.info(f"Calculating value for position: {ticker}")

        try:
            # Get current price if not provided
            if current_price is None:
                price_data = self.market_service.get_current_price(ticker)
                if not price_data:
                    raise PortfolioError(f"Could not fetch price for {ticker}")
                current_price = price_data['price']
                price_currency = price_data.get('currency', 'USD')
            else:
                price_currency = position.get('currency') or 'USD'

            # Calculate current value
            current_value = position['quantity'] * current_price

            # Convert to base currency if needed
            base_currency = self.currency_service.base_currency
            if price_currency != base_currency:
                current_value_base = self.currency_service.convert(
                    current_value,
                    price_currency,
                    base_currency
                )
            else:
                current_value_base = current_value

            # Calculate P&L
            unrealized_gain = current_value_base - position['total_cost']
            unrealized_gain_pct = (unrealized_gain / position['total_cost']) * 100 if position['total_cost'] > 0 else 0

            result = {
                'ticker': ticker,
                'quantity': position['quantity'],
                'avg_cost_basis': position['avg_cost_basis'],
                'total_cost': position['total_cost'],
                'current_price': current_price,
                'price_currency': price_currency,
                'current_value': current_value,
                'current_value_base_currency': current_value_base,
                'base_currency': base_currency,
                'unrealized_gain': unrealized_gain,
                'unrealized_gain_percent': unrealized_gain_pct,
                'sector': position.get('sector'),
                'industry': position.get('industry'),
                'asset_type': position.get('asset_type')
            }

            logger.success(
                f"{ticker}: value={current_value_base:.2f} {base_currency}, "
                f"P&L={unrealized_gain:+.2f} ({unrealized_gain_pct:+.2f}%)"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to calculate position value for {ticker}: {e}")
            raise PortfolioError(f"Failed to calculate position value: {e}")

    def get_portfolio_summary(self) -> Dict[str, Any]:
        """
        Get complete portfolio summary with all positions and totals.

        Returns:
            Dictionary with portfolio summary
        """
        logger.info("Calculating portfolio summary")

        try:
            positions = self.get_all_positions()

            if not positions:
                logger.info("No positions in portfolio")
                return {
                    'total_positions': 0,
                    'total_value': 0.0,
                    'total_cost': 0.0,
                    'total_unrealized_gain': 0.0,
                    'total_unrealized_gain_percent': 0.0,
                    'positions': [],
                    'base_currency': self.currency_service.base_currency,
                    'timestamp': datetime.utcnow()
                }

            # Calculate value for each position
            position_values = []
            total_value = 0.0
            total_cost = 0.0

            for position in positions:
                try:
                    value_data = self.calculate_position_value(position)
                    position_values.append(value_data)
                    total_value += value_data['current_value_base_currency']
                    total_cost += position['total_cost']
                except Exception as e:
                    ticker = position.get('ticker', 'unknown')
                    logger.warning(f"Skipping position {ticker}: {e}")

            # Calculate totals
            total_unrealized_gain = total_value - total_cost
            total_unrealized_gain_pct = (total_unrealized_gain / total_cost) * 100 if total_cost > 0 else 0

            # Sort positions by value (descending)
            position_values.sort(key=lambda x: x['current_value_base_currency'], reverse=True)

            summary = {
                'total_positions': len(position_values),
                'total_value': total_value,
                'total_cost': total_cost,
                'total_unrealized_gain': total_unrealized_gain,
                'total_unrealized_gain_percent': total_unrealized_gain_pct,
                'positions': position_values,
                'base_currency': self.currency_service.base_currency,
                'timestamp': datetime.utcnow()
            }

            logger.success(
                f"Portfolio summary: {len(position_values)} positions, "
                f"value={total_value:.2f}, P&L={total_unrealized_gain:+.2f} ({total_unrealized_gain_pct:+.2f}%)"
            )

            return summary

        except Exception as e:
            logger.error(f"Failed to calculate portfolio summary: {e}")
            raise PortfolioError(f"Failed to calculate portfolio summary: {e}")

    def get_sector_allocation(self) -> Dict[str, float]:
        """
        Calculate portfolio allocation by sector.

        Returns:
            Dictionary mapping sector to percentage
        """
        logger.info("Calculating sector allocation")

        summary = self.get_portfolio_summary()
        total_value = summary['total_value']

        if total_value == 0:
            return {}

        sector_values = {}
        for position in summary['positions']:
            sector = position.get('sector', 'Unknown')
            value = position['current_value_base_currency']

            if sector in sector_values:
                sector_values[sector] += value
            else:
                sector_values[sector] = value

        # Convert to percentages
        sector_allocation = {
            sector: (value / total_value) * 100
            for sector, value in sector_values.items()
        }

        # Sort by allocation (descending)
        sector_allocation = dict(
            sorted(sector_allocation.items(), key=lambda x: x[1], reverse=True)
        )

        logger.info(f"Sector allocation: {len(sector_allocation)} sectors")
        return sector_allocation

    def get_asset_allocation(self) -> Dict[str, float]:
        """
        Calculate portfolio allocation by asset type.

        Returns:
            Dictionary mapping asset type to percentage
        """
        logger.info("Calculating asset allocation")

        summary = self.get_portfolio_summary()
        total_value = summary['total_value']

        if total_value == 0:
            return {}

        asset_values = {}
        for position in summary['positions']:
            asset_type = position.get('asset_type', 'STOCK')
            value = position['current_value_base_currency']

            if asset_type in asset_values:
                asset_values[asset_type] += value
            else:
                asset_values[asset_type] = value

        # Convert to percentages
        asset_allocation = {
            asset_type: (value / total_value) * 100
            for asset_type, value in asset_values.items()
        }

        logger.info(f"Asset allocation: {asset_allocation}")
        return asset_allocation

    def get_currency_exposure(self) -> Dict[str, float]:
        """
        Calculate portfolio exposure by currency.

        Returns:
            Dictionary mapping currency to percentage
        """
        logger.info("Calculating currency exposure")

        positions = self.get_all_positions()
        total_value = 0.0
        currency_values = {}

        for position in positions:
            try:
                value_data = self.calculate_position_value(position)
                currency = value_data['price_currency']
                value = value_data['current_value']

                if currency in currency_values:
                    currency_values[currency] += value
                else:
                    currency_values[currency] = value

                total_value += value_data['current_value_base_currency']
            except Exception as e:
                logger.warning(f"Skipping position {position.ticker}: {e}")

        if total_value == 0:
            return {}

        # Convert values to base currency and percentages
        currency_allocation = {}
        for currency, value in currency_values.items():
            value_in_base = self.currency_service.convert(
                value,
                currency,
                self.currency_service.base_currency
            )
            currency_allocation[currency] = (value_in_base / total_value) * 100

        logger.info(f"Currency exposure: {currency_allocation}")
        return currency_allocation

    def get_top_holdings(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get top holdings by value.

        Args:
            limit: Number of top holdings to return

        Returns:
            List of top holdings
        """
        summary = self.get_portfolio_summary()
        top_holdings = summary['positions'][:limit]

        logger.info(f"Retrieved top {len(top_holdings)} holdings")
        return top_holdings

    def calculate_realized_gains(
        self,
        ticker: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Calculate realized gains from sell transactions.

        Args:
            ticker: Filter by ticker (optional)
            start_date: Start date (optional)
            end_date: End date (optional)

        Returns:
            Dictionary with realized gains
        """
        logger.info(f"Calculating realized gains for {ticker or 'all positions'}")

        with self.db.session_scope() as session:
            # Get all sell transactions
            sells = TransactionRepository.get_all(
                session,
                ticker=ticker,
                transaction_type='SELL',
                start_date=start_date,
                end_date=end_date
            )

            total_proceeds = 0.0
            total_cost_basis = 0.0

            for sell in sells:
                proceeds = (sell.quantity * sell.price) - sell.fees
                total_proceeds += proceeds

                # For simplicity, use average cost basis from current position
                # In real implementation, should track individual lots (FIFO/LIFO)
                position = PositionRepository.get_by_ticker(session, sell.ticker)
                if position:
                    cost_basis = sell.quantity * position.avg_cost_basis
                    total_cost_basis += cost_basis

            realized_gain = total_proceeds - total_cost_basis

            result = {
                'total_proceeds': total_proceeds,
                'total_cost_basis': total_cost_basis,
                'realized_gain': realized_gain,
                'realized_gain_percent': (realized_gain / total_cost_basis) * 100 if total_cost_basis > 0 else 0,
                'number_of_sells': len(sells),
                'base_currency': self.currency_service.base_currency
            }

            logger.info(f"Realized gains: {realized_gain:+.2f} ({result['realized_gain_percent']:+.2f}%)")
            return result

    def enrich_all_positions(self):
        """
        Enrich all positions with sector, industry, company info from market data.
        This should be run periodically to keep position metadata updated.
        """
        logger.info("Enriching all positions with market data")

        positions = self.get_all_positions()
        updated_count = 0

        with self.db.session_scope() as session:
            for position in positions:
                try:
                    enrichment = self.market_service.enrich_position_data(position.ticker)

                    if enrichment:
                        PositionRepository.update(
                            session,
                            position.id,
                            company_name=enrichment.get('company_name'),
                            sector=enrichment.get('sector'),
                            industry=enrichment.get('industry'),
                            asset_type=enrichment.get('asset_type'),
                            exchange=enrichment.get('exchange'),
                            currency=enrichment.get('currency')
                        )
                        updated_count += 1
                        logger.info(f"Enriched position: {position.ticker}")
                except Exception as e:
                    logger.warning(f"Failed to enrich position {position.ticker}: {e}")

        logger.success(f"Enriched {updated_count}/{len(positions)} positions")
