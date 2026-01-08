"""
Diversification Analytics - Portfolio allocation and concentration analysis.
Analyzes sector, geographic, asset class, and currency diversification.
"""

from typing import Dict, Any, List
import numpy as np
from loguru import logger


class DiversificationAnalytics:
    """
    Analyzes portfolio diversification across multiple dimensions.
    Calculates allocation percentages, concentration metrics, and diversity scores.
    """

    def __init__(self):
        """Initialize diversification analytics."""
        logger.info("Diversification analytics initialized")

    def calculate_allocation(
        self,
        positions: List[Dict[str, Any]],
        group_by: str = 'sector'
    ) -> Dict[str, float]:
        """
        Calculate allocation percentages by a grouping dimension.

        Args:
            positions: List of position dictionaries with value info
            group_by: Dimension to group by ('sector', 'industry', 'asset_type', 'currency', etc.)

        Returns:
            Dictionary mapping group to percentage allocation
        """
        if not positions:
            return {}

        # Calculate total value
        total_value = sum(p.get('current_value_base_currency', 0) for p in positions)

        if total_value == 0:
            return {}

        # Group by dimension
        allocations = {}
        for position in positions:
            group = position.get(group_by, 'Unknown')
            value = position.get('current_value_base_currency', 0)

            if group in allocations:
                allocations[group] += value
            else:
                allocations[group] = value

        # Convert to percentages
        allocation_pct = {
            group: (value / total_value) * 100
            for group, value in allocations.items()
        }

        # Sort by allocation (descending)
        allocation_pct = dict(
            sorted(allocation_pct.items(), key=lambda x: x[1], reverse=True)
        )

        return allocation_pct

    def calculate_herfindahl_index(
        self,
        allocations: Dict[str, float]
    ) -> float:
        """
        Calculate Herfindahl-Hirschman Index (HHI) for concentration.
        HHI ranges from 0 (perfect diversification) to 10,000 (complete concentration).

        Args:
            allocations: Dictionary of allocation percentages

        Returns:
            HHI score
        """
        if not allocations:
            return 0.0

        # Sum of squared percentages
        hhi = sum(pct ** 2 for pct in allocations.values())

        return hhi

    def calculate_diversity_score(
        self,
        allocations: Dict[str, float]
    ) -> float:
        """
        Calculate diversity score (inverse of HHI, normalized 0-100).
        Higher score = more diversified.

        Args:
            allocations: Dictionary of allocation percentages

        Returns:
            Diversity score (0-100)
        """
        if not allocations or len(allocations) == 1:
            return 0.0

        hhi = self.calculate_herfindahl_index(allocations)

        # Maximum possible HHI is 10,000 (one holding at 100%)
        # Minimum HHI is 10,000/n where n is number of holdings
        n = len(allocations)
        min_hhi = 10000 / n  # Perfectly equal distribution

        # Normalize to 0-100 scale
        if hhi >= 10000:
            return 0.0

        diversity_score = ((10000 - hhi) / (10000 - min_hhi)) * 100

        return min(100.0, max(0.0, diversity_score))

    def calculate_effective_holdings(
        self,
        allocations: Dict[str, float]
    ) -> float:
        """
        Calculate effective number of holdings (inverse of HHI).
        Represents the "equivalent" number of equal-weighted holdings.

        Args:
            allocations: Dictionary of allocation percentages

        Returns:
            Effective number of holdings
        """
        if not allocations:
            return 0.0

        hhi = self.calculate_herfindahl_index(allocations)

        if hhi == 0:
            return 0.0

        effective_n = 10000 / hhi

        return effective_n

    def analyze_sector_allocation(
        self,
        positions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze sector allocation and concentration.

        Args:
            positions: List of position dictionaries

        Returns:
            Dictionary with sector analysis
        """
        logger.info("Analyzing sector allocation")

        allocation = self.calculate_allocation(positions, 'sector')

        if not allocation:
            return {
                'allocation': {},
                'herfindahl_index': 0.0,
                'diversity_score': 0.0,
                'effective_holdings': 0.0,
                'top_sector': None,
                'top_sector_percentage': 0.0,
                'number_of_sectors': 0
            }

        top_sector = max(allocation.items(), key=lambda x: x[1])

        return {
            'allocation': allocation,
            'herfindahl_index': self.calculate_herfindahl_index(allocation),
            'diversity_score': self.calculate_diversity_score(allocation),
            'effective_holdings': self.calculate_effective_holdings(allocation),
            'top_sector': top_sector[0],
            'top_sector_percentage': top_sector[1],
            'number_of_sectors': len(allocation)
        }

    def analyze_asset_allocation(
        self,
        positions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze asset class allocation (stocks, ETFs, bonds, etc.).

        Args:
            positions: List of position dictionaries

        Returns:
            Dictionary with asset class analysis
        """
        logger.info("Analyzing asset allocation")

        allocation = self.calculate_allocation(positions, 'asset_type')

        if not allocation:
            return {
                'allocation': {},
                'herfindahl_index': 0.0,
                'diversity_score': 0.0,
                'number_of_asset_types': 0
            }

        return {
            'allocation': allocation,
            'herfindahl_index': self.calculate_herfindahl_index(allocation),
            'diversity_score': self.calculate_diversity_score(allocation),
            'number_of_asset_types': len(allocation)
        }

    def analyze_currency_exposure(
        self,
        positions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze currency exposure.

        Args:
            positions: List of position dictionaries

        Returns:
            Dictionary with currency analysis
        """
        logger.info("Analyzing currency exposure")

        # Group by price_currency (the currency the stock trades in)
        if not positions:
            return {
                'allocation': {},
                'number_of_currencies': 0
            }

        total_value = sum(p.get('current_value_base_currency', 0) for p in positions)

        if total_value == 0:
            return {
                'allocation': {},
                'number_of_currencies': 0
            }

        currency_values = {}
        for position in positions:
            currency = position.get('currency', 'USD')
            value = position.get('current_value_base_currency', 0)

            if currency in currency_values:
                currency_values[currency] += value
            else:
                currency_values[currency] = value

        # Convert to percentages
        allocation = {
            currency: (value / total_value) * 100
            for currency, value in currency_values.items()
        }

        # Sort
        allocation = dict(sorted(allocation.items(), key=lambda x: x[1], reverse=True))

        return {
            'allocation': allocation,
            'number_of_currencies': len(allocation)
        }

    def analyze_geographic_allocation(
        self,
        positions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze geographic allocation based on exchange.
        Maps exchanges to regions.

        Args:
            positions: List of position dictionaries

        Returns:
            Dictionary with geographic analysis
        """
        logger.info("Analyzing geographic allocation")

        # Exchange to region mapping
        EXCHANGE_TO_REGION = {
            'NASDAQ': 'North America',
            'NYSE': 'North America',
            'AMEX': 'North America',
            'LSE': 'Europe',
            'XLON': 'Europe',
            'FRA': 'Europe',
            'PAR': 'Europe',
            'ETR': 'Europe',
            'PSE': 'Europe',  # Prague Stock Exchange
            'TSE': 'Asia',
            'HKG': 'Asia',
            'SSE': 'Asia',
        }

        if not positions:
            return {
                'allocation': {},
                'number_of_regions': 0
            }

        total_value = sum(p.get('current_value_base_currency', 0) for p in positions)

        if total_value == 0:
            return {
                'allocation': {},
                'number_of_regions': 0
            }

        region_values = {}
        for position in positions:
            exchange = position.get('exchange', 'Unknown')
            region = EXCHANGE_TO_REGION.get(exchange, 'Other')
            value = position.get('current_value_base_currency', 0)

            if region in region_values:
                region_values[region] += value
            else:
                region_values[region] = value

        # Convert to percentages
        allocation = {
            region: (value / total_value) * 100
            for region, value in region_values.items()
        }

        # Sort
        allocation = dict(sorted(allocation.items(), key=lambda x: x[1], reverse=True))

        return {
            'allocation': allocation,
            'number_of_regions': len(allocation)
        }

    def analyze_top_holdings(
        self,
        positions: List[Dict[str, Any]],
        top_n: int = 10
    ) -> Dict[str, Any]:
        """
        Analyze top holdings concentration.

        Args:
            positions: List of position dictionaries
            top_n: Number of top holdings to analyze

        Returns:
            Dictionary with top holdings analysis
        """
        logger.info(f"Analyzing top {top_n} holdings")

        if not positions:
            return {
                'top_holdings': [],
                'top_n_percentage': 0.0,
                'concentration_risk': 'N/A'
            }

        # Sort by value
        sorted_positions = sorted(
            positions,
            key=lambda x: x.get('current_value_base_currency', 0),
            reverse=True
        )

        total_value = sum(p.get('current_value_base_currency', 0) for p in positions)

        if total_value == 0:
            return {
                'top_holdings': [],
                'top_n_percentage': 0.0,
                'concentration_risk': 'N/A'
            }

        # Get top N
        top_holdings = []
        top_n_value = 0.0

        for i, position in enumerate(sorted_positions[:top_n]):
            value = position.get('current_value_base_currency', 0)
            percentage = (value / total_value) * 100
            top_n_value += value

            top_holdings.append({
                'rank': i + 1,
                'ticker': position.get('ticker'),
                'value': value,
                'percentage': percentage
            })

        top_n_percentage = (top_n_value / total_value) * 100

        # Assess concentration risk
        if top_n_percentage > 75:
            risk = 'High'
        elif top_n_percentage > 50:
            risk = 'Medium'
        else:
            risk = 'Low'

        return {
            'top_holdings': top_holdings,
            'top_n': len(top_holdings),
            'top_n_percentage': top_n_percentage,
            'concentration_risk': risk
        }

    def analyze_diversification(
        self,
        positions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Comprehensive diversification analysis.

        Args:
            positions: List of position dictionaries with value info

        Returns:
            Dictionary with all diversification metrics
        """
        logger.info("Running comprehensive diversification analysis")

        if not positions:
            return {
                'sector': {},
                'asset_class': {},
                'currency': {},
                'geographic': {},
                'top_holdings': {},
                'overall_diversity_score': 0.0
            }

        # Run all analyses
        sector = self.analyze_sector_allocation(positions)
        asset_class = self.analyze_asset_allocation(positions)
        currency = self.analyze_currency_exposure(positions)
        geographic = self.analyze_geographic_allocation(positions)
        top_holdings = self.analyze_top_holdings(positions, top_n=10)

        # Calculate overall diversity score (average of sector and asset diversity)
        sector_score = sector.get('diversity_score', 0)
        asset_score = asset_class.get('diversity_score', 0)
        overall_score = (sector_score + asset_score) / 2

        result = {
            'sector': sector,
            'asset_class': asset_class,
            'currency': currency,
            'geographic': geographic,
            'top_holdings': top_holdings,
            'overall_diversity_score': overall_score,
            'total_positions': len(positions)
        }

        logger.success(f"Diversification analysis complete: {len(positions)} positions, diversity score={overall_score:.2f}")

        return result
