"""
Portfolio Tools - LangChain tools for portfolio analysis.
These tools allow the agent to query portfolio data and metrics.
"""

from typing import Optional, Dict, Any
from langchain_core.tools import tool
from loguru import logger

from ..services.portfolio_service import PortfolioService
from ..services.market_service import MarketService
from ..services.currency_service import CurrencyService
from ..data.database import Database


# Initialize services
_db = Database()
_market_service = MarketService()
_currency_service = CurrencyService()
_portfolio_service = PortfolioService(_db, _market_service, _currency_service)


@tool
def get_portfolio_summary_tool() -> str:
    """
    Get a comprehensive summary of the current portfolio.

    Returns:
        Portfolio summary including total value, positions count, returns, and top holdings

    This tool provides an overview of:
    - Total portfolio value (in base currency)
    - Total cost basis
    - Total return (absolute and percentage)
    - Number of positions
    - List of all positions with current values
    """
    try:
        logger.info("Tool: Getting portfolio summary")

        summary = _portfolio_service.get_portfolio_summary()

        result = "Portfolio Summary:\n\n"
        result += f"Total Value: ${summary['total_value']:.2f}\n"
        result += f"Total Cost: ${summary['total_cost']:.2f}\n"
        result += f"Unrealized Gain/Loss: ${summary['total_unrealized_gain']:.2f} ({summary['total_unrealized_gain_percent']:.2f}%)\n"
        result += f"Number of Positions: {summary['total_positions']}\n\n"

        if summary['positions']:
            result += "Current Positions:\n"
            for pos in summary['positions']:
                result += f"  • {pos['ticker']}: {pos['quantity']} shares @ ${pos['avg_cost_basis']:.2f} avg cost"
                result += f" | Current: ${pos.get('current_price', 0):.2f}"
                result += f" | Value: ${pos['current_value_base_currency']:.2f}"
                result += f" | Return: {pos.get('unrealized_gain_percent', 0):.2f}%\n"
        else:
            result += "No positions in portfolio.\n"

        return result

    except Exception as e:
        logger.error(f"Error getting portfolio summary: {e}")
        return f" Error getting portfolio summary: {str(e)}"


@tool
def get_positions_tool(ticker: Optional[str] = None) -> str:
    """
    Get detailed information about portfolio positions.

    Args:
        ticker: Filter by specific ticker symbol (optional). If provided, returns only that position.

    Returns:
        Detailed position information including quantity, cost basis, current value, and returns

    Examples:
        - All positions: get_positions_tool()
        - Specific position: get_positions_tool(ticker='AAPL')
    """
    try:
        logger.info(f"Tool: Getting positions (ticker={ticker})")

        summary = _portfolio_service.get_portfolio_summary()
        positions = summary['positions']

        if ticker:
            positions = [p for p in positions if p['ticker'].upper() == ticker.upper()]
            if not positions:
                return f" No position found for ticker: {ticker}"

        if not positions:
            return "No positions in portfolio."

        result = f"Found {len(positions)} position(s):\n\n"

        for pos in positions:
            result += f"{pos['ticker']}:\n"
            result += f"   Quantity: {pos['quantity']} shares\n"
            result += f"   Average Cost: {pos['currency']} {pos['avg_cost_basis']:.2f}\n"
            result += f"   Total Cost: {pos['currency']} {pos['total_cost']:.2f}\n"

            # Current market data (if available)
            if 'current_price' in pos and pos['current_price']:
                result += f"   Current Price: {pos['currency']} {pos['current_price']:.2f}\n"
                result += f"   Current Value: ${pos['current_value_base_currency']:.2f}\n"
                result += f"   Unrealized Gain/Loss: ${pos.get('unrealized_gain', 0):.2f}\n"
                result += f"   Return: {pos.get('unrealized_gain_percent', 0):.2f}%\n"

            if pos.get('exchange'):
                result += f"   Exchange: {pos['exchange']}\n"

            result += "\n"

        return result

    except Exception as e:
        logger.error(f"Error getting positions: {e}")
        return f" Error getting positions: {str(e)}"


@tool
def calculate_portfolio_metrics_tool() -> str:
    """
    Calculate advanced portfolio metrics and analytics.

    Returns:
        Comprehensive portfolio metrics including:
        - Performance metrics (returns, CAGR)
        - Risk metrics (volatility, Sharpe ratio, max drawdown)
        - Diversification metrics (sector allocation, concentration)
        - Asset allocation

    Note: This provides a quick overview. For detailed analysis, use the generate_report function.
    """
    try:
        logger.info("Tool: Calculating portfolio metrics")

        # Get portfolio summary
        summary = _portfolio_service.get_portfolio_summary()

        if summary['total_positions'] == 0:
            return "Cannot calculate metrics for empty portfolio."

        result = "Portfolio Metrics:\n\n"

        # Basic Performance
        result += "Performance:\n"
        result += f"  Unrealized Gain/Loss: {summary['total_unrealized_gain_percent']:.2f}%\n"
        result += f"  Absolute Gain/Loss: ${summary['total_unrealized_gain']:.2f}\n"
        result += f"  Portfolio Value: ${summary['total_value']:.2f}\n"
        result += f"  Cost Basis: ${summary['total_cost']:.2f}\n\n"

        # Position count and concentration
        result += f"Holdings:\n"
        result += f"  Number of Positions: {summary['total_positions']}\n"

        # Top holdings
        if summary['positions']:
            sorted_positions = sorted(
                summary['positions'],
                key=lambda x: x['current_value_base_currency'],
                reverse=True
            )

            total_value = summary['total_value']
            result += f"\nTop Holdings:\n"
            for i, pos in enumerate(sorted_positions[:5], 1):
                allocation_pct = (pos['current_value_base_currency'] / total_value * 100) if total_value > 0 else 0
                result += f"  {i}. {pos['ticker']}: ${pos['current_value_base_currency']:.2f} ({allocation_pct:.1f}%)\n"

        result += "\nFor detailed analytics including risk metrics, diversification analysis, and benchmarking, request a full portfolio report."

        return result

    except Exception as e:
        logger.error(f"Error calculating portfolio metrics: {e}")
        return f" Error calculating portfolio metrics: {str(e)}"


# Export all tools as a list
PORTFOLIO_TOOLS = [
    get_portfolio_summary_tool,
    get_positions_tool,
    calculate_portfolio_metrics_tool
]
