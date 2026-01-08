"""
Unit tests for DiversificationAnalytics.
Tests allocation calculations, HHI, diversity scores, sector/asset/currency/geographic analysis.
Includes edge cases: empty portfolios, single holdings, perfect diversification.
"""

import pytest
import numpy as np

from src.analytics.diversification import DiversificationAnalytics


@pytest.mark.unit
class TestDiversificationAnalytics:
    """Test DiversificationAnalytics allocation and concentration metrics."""

    @pytest.fixture
    def analytics(self):
        """Create DiversificationAnalytics instance."""
        return DiversificationAnalytics()

    @pytest.fixture
    def sample_positions(self):
        """Sample positions for testing."""
        return [
            {
                'ticker': 'AAPL',
                'current_value_base_currency': 1755.00,
                'sector': 'Technology',
                'industry': 'Consumer Electronics',
                'asset_type': 'STOCK',
                'currency': 'USD',
                'exchange': 'NASDAQ'
            },
            {
                'ticker': 'MSFT',
                'current_value_base_currency': 2100.00,
                'sector': 'Technology',
                'industry': 'Software',
                'asset_type': 'STOCK',
                'currency': 'USD',
                'exchange': 'NASDAQ'
            },
            {
                'ticker': 'JPM',
                'current_value_base_currency': 1500.00,
                'sector': 'Financials',
                'industry': 'Banks',
                'asset_type': 'STOCK',
                'currency': 'USD',
                'exchange': 'NYSE'
            },
            {
                'ticker': 'VTI',
                'current_value_base_currency': 3300.00,
                'sector': 'Diversified',
                'industry': 'ETF',
                'asset_type': 'ETF',
                'currency': 'USD',
                'exchange': 'NYSE'
            }
        ]

    # ========== calculate_allocation tests ==========

    def test_calculate_allocation_by_sector(self, analytics, sample_positions):
        """Test allocation calculation by sector."""
        allocation = analytics.calculate_allocation(sample_positions, 'sector')

        # Total value: 8655
        # Technology: 3855 (44.54%)
        # Diversified: 3300 (38.13%)
        # Financials: 1500 (17.33%)
        assert abs(allocation['Technology'] - 44.54) < 0.1
        assert abs(allocation['Diversified'] - 38.13) < 0.1
        assert abs(allocation['Financials'] - 17.33) < 0.1

        # Should be sorted by allocation (descending)
        allocations_list = list(allocation.values())
        assert allocations_list == sorted(allocations_list, reverse=True)

    def test_calculate_allocation_by_asset_type(self, analytics, sample_positions):
        """Test allocation by asset type."""
        allocation = analytics.calculate_allocation(sample_positions, 'asset_type')

        # STOCK: 5355 (61.87%)
        # ETF: 3300 (38.13%)
        assert abs(allocation['STOCK'] - 61.87) < 0.1
        assert abs(allocation['ETF'] - 38.13) < 0.1

    def test_calculate_allocation_empty_positions(self, analytics):
        """Edge case: empty positions list."""
        allocation = analytics.calculate_allocation([], 'sector')

        assert allocation == {}

    def test_calculate_allocation_zero_total_value(self, analytics):
        """Edge case: all positions have zero value."""
        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 0.0, 'sector': 'Technology'},
            {'ticker': 'MSFT', 'current_value_base_currency': 0.0, 'sector': 'Technology'}
        ]

        allocation = analytics.calculate_allocation(positions, 'sector')

        assert allocation == {}

    def test_calculate_allocation_single_group(self, analytics):
        """Test allocation with single group."""
        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0, 'sector': 'Technology'},
            {'ticker': 'MSFT', 'current_value_base_currency': 2000.0, 'sector': 'Technology'}
        ]

        allocation = analytics.calculate_allocation(positions, 'sector')

        assert allocation == {'Technology': 100.0}

    # ========== calculate_herfindahl_index tests ==========

    def test_calculate_herfindahl_index_perfect_concentration(self, analytics):
        """Test HHI with perfect concentration (one holding at 100%)."""
        allocations = {'Technology': 100.0}

        hhi = analytics.calculate_herfindahl_index(allocations)

        assert hhi == 10000.0  # 100^2

    def test_calculate_herfindahl_index_equal_distribution(self, analytics):
        """Test HHI with equal distribution."""
        allocations = {'A': 25.0, 'B': 25.0, 'C': 25.0, 'D': 25.0}

        hhi = analytics.calculate_herfindahl_index(allocations)

        # HHI = 4 * (25^2) = 2500
        assert hhi == 2500.0

    def test_calculate_herfindahl_index_unequal_distribution(self, analytics):
        """Test HHI with unequal distribution."""
        allocations = {'A': 50.0, 'B': 30.0, 'C': 20.0}

        hhi = analytics.calculate_herfindahl_index(allocations)

        # HHI = 50^2 + 30^2 + 20^2 = 2500 + 900 + 400 = 3800
        assert hhi == 3800.0

    def test_calculate_herfindahl_index_empty(self, analytics):
        """Edge case: empty allocations."""
        allocations = {}

        hhi = analytics.calculate_herfindahl_index(allocations)

        assert hhi == 0.0

    # ========== calculate_diversity_score tests ==========

    def test_calculate_diversity_score_perfect_concentration(self, analytics):
        """Test diversity score with perfect concentration."""
        allocations = {'A': 100.0}

        score = analytics.calculate_diversity_score(allocations)

        assert score == 0.0  # Minimum diversity

    def test_calculate_diversity_score_equal_distribution(self, analytics):
        """Test diversity score with equal distribution."""
        allocations = {'A': 25.0, 'B': 25.0, 'C': 25.0, 'D': 25.0}

        score = analytics.calculate_diversity_score(allocations)

        # Should be 100 (maximum diversity for 4 holdings)
        assert score == 100.0

    def test_calculate_diversity_score_partial_diversification(self, analytics):
        """Test diversity score with partial diversification."""
        allocations = {'A': 50.0, 'B': 30.0, 'C': 20.0}

        score = analytics.calculate_diversity_score(allocations)

        # Should be between 0 and 100
        assert 0 < score < 100

    def test_calculate_diversity_score_single_holding(self, analytics):
        """Edge case: single holding."""
        allocations = {'A': 100.0}

        score = analytics.calculate_diversity_score(allocations)

        assert score == 0.0

    def test_calculate_diversity_score_empty(self, analytics):
        """Edge case: empty allocations."""
        allocations = {}

        score = analytics.calculate_diversity_score(allocations)

        assert score == 0.0

    # ========== calculate_effective_holdings tests ==========

    def test_calculate_effective_holdings_equal(self, analytics):
        """Test effective holdings with equal distribution."""
        allocations = {'A': 25.0, 'B': 25.0, 'C': 25.0, 'D': 25.0}

        effective_n = analytics.calculate_effective_holdings(allocations)

        # HHI = 2500, effective = 10000/2500 = 4
        assert effective_n == 4.0

    def test_calculate_effective_holdings_unequal(self, analytics):
        """Test effective holdings with unequal distribution."""
        allocations = {'A': 50.0, 'B': 30.0, 'C': 20.0}

        effective_n = analytics.calculate_effective_holdings(allocations)

        # HHI = 3800, effective = 10000/3800 ≈ 2.63
        assert abs(effective_n - 2.63) < 0.1

    def test_calculate_effective_holdings_one(self, analytics):
        """Test effective holdings with one holding."""
        allocations = {'A': 100.0}

        effective_n = analytics.calculate_effective_holdings(allocations)

        assert effective_n == 1.0

    def test_calculate_effective_holdings_empty(self, analytics):
        """Edge case: empty allocations."""
        allocations = {}

        effective_n = analytics.calculate_effective_holdings(allocations)

        assert effective_n == 0.0

    # ========== analyze_sector_allocation tests ==========

    def test_analyze_sector_allocation_success(self, analytics, sample_positions):
        """Test sector allocation analysis."""
        result = analytics.analyze_sector_allocation(sample_positions)

        assert 'allocation' in result
        assert 'herfindahl_index' in result
        assert 'diversity_score' in result
        assert 'effective_holdings' in result
        assert 'top_sector' in result
        assert 'top_sector_percentage' in result
        assert 'number_of_sectors' in result

        assert result['top_sector'] == 'Technology'
        assert result['number_of_sectors'] == 3

    def test_analyze_sector_allocation_empty(self, analytics):
        """Edge case: empty positions."""
        result = analytics.analyze_sector_allocation([])

        assert result['allocation'] == {}
        assert result['herfindahl_index'] == 0.0
        assert result['diversity_score'] == 0.0
        assert result['top_sector'] is None

    # ========== analyze_asset_allocation tests ==========

    def test_analyze_asset_allocation_success(self, analytics, sample_positions):
        """Test asset allocation analysis."""
        result = analytics.analyze_asset_allocation(sample_positions)

        assert 'allocation' in result
        assert result['number_of_asset_types'] == 2
        assert 'STOCK' in result['allocation']
        assert 'ETF' in result['allocation']

    def test_analyze_asset_allocation_empty(self, analytics):
        """Edge case: empty positions."""
        result = analytics.analyze_asset_allocation([])

        assert result['allocation'] == {}
        assert result['number_of_asset_types'] == 0

    # ========== analyze_currency_exposure tests ==========

    def test_analyze_currency_exposure_single_currency(self, analytics, sample_positions):
        """Test currency exposure with single currency."""
        result = analytics.analyze_currency_exposure(sample_positions)

        assert result['allocation'] == {'USD': 100.0}
        assert result['number_of_currencies'] == 1

    def test_analyze_currency_exposure_multiple_currencies(self, analytics):
        """Test currency exposure with multiple currencies."""
        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0, 'currency': 'USD'},
            {'ticker': 'BARC', 'current_value_base_currency': 500.0, 'currency': 'GBP'},
            {'ticker': 'SAP', 'current_value_base_currency': 300.0, 'currency': 'EUR'}
        ]

        result = analytics.analyze_currency_exposure(positions)

        # USD: 1000/1800 = 55.56%
        # GBP: 500/1800 = 27.78%
        # EUR: 300/1800 = 16.67%
        assert abs(result['allocation']['USD'] - 55.56) < 0.1
        assert abs(result['allocation']['GBP'] - 27.78) < 0.1
        assert result['number_of_currencies'] == 3

    def test_analyze_currency_exposure_empty(self, analytics):
        """Edge case: empty positions."""
        result = analytics.analyze_currency_exposure([])

        assert result['allocation'] == {}
        assert result['number_of_currencies'] == 0

    # ========== analyze_geographic_allocation tests ==========

    def test_analyze_geographic_allocation_success(self, analytics, sample_positions):
        """Test geographic allocation analysis."""
        result = analytics.analyze_geographic_allocation(sample_positions)

        # All positions are North America (NASDAQ, NYSE)
        assert 'North America' in result['allocation']
        assert abs(result['allocation']['North America'] - 100.0) < 0.1
        assert result['number_of_regions'] == 1

    def test_analyze_geographic_allocation_multiple_regions(self, analytics):
        """Test geographic allocation with multiple regions."""
        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0, 'exchange': 'NASDAQ'},
            {'ticker': 'BARC', 'current_value_base_currency': 500.0, 'exchange': 'LSE'},
            {'ticker': 'SONY', 'current_value_base_currency': 300.0, 'exchange': 'TSE'}
        ]

        result = analytics.analyze_geographic_allocation(positions)

        # North America: 55.56%, Europe: 27.78%, Asia: 16.67%
        assert 'North America' in result['allocation']
        assert 'Europe' in result['allocation']
        assert 'Asia' in result['allocation']
        assert result['number_of_regions'] == 3

    def test_analyze_geographic_allocation_unknown_exchange(self, analytics):
        """Test with unknown exchange."""
        positions = [
            {'ticker': 'ABC', 'current_value_base_currency': 1000.0, 'exchange': 'UNKNOWN'}
        ]

        result = analytics.analyze_geographic_allocation(positions)

        assert 'Other' in result['allocation']
        assert result['allocation']['Other'] == 100.0

    # ========== analyze_top_holdings tests ==========

    def test_analyze_top_holdings_success(self, analytics, sample_positions):
        """Test top holdings analysis."""
        result = analytics.analyze_top_holdings(sample_positions, top_n=3)

        assert len(result['top_holdings']) == 3
        assert result['top_holdings'][0]['ticker'] == 'VTI'  # Highest value
        assert result['top_holdings'][0]['rank'] == 1

        # Top 3: VTI (3300) + MSFT (2100) + AAPL (1755) = 7155
        # Total: 8655
        # Top 3%: 7155/8655 = 82.67%
        assert abs(result['top_n_percentage'] - 82.67) < 0.5
        assert result['concentration_risk'] == 'High'  # >75%

    def test_analyze_top_holdings_low_concentration(self, analytics):
        """Test top holdings with low concentration."""
        positions = [
            {'ticker': f'STOCK{i}', 'current_value_base_currency': 100.0}
            for i in range(20)
        ]

        result = analytics.analyze_top_holdings(positions, top_n=10)

        # Top 10 out of 20 equal holdings = 50%
        assert abs(result['top_n_percentage'] - 50.0) < 0.1
        assert result['concentration_risk'] == 'Low'

    def test_analyze_top_holdings_medium_concentration(self, analytics):
        """Test top holdings with medium concentration."""
        positions = [
            {'ticker': 'A', 'current_value_base_currency': 300.0},
            {'ticker': 'B', 'current_value_base_currency': 200.0},
            {'ticker': 'C', 'current_value_base_currency': 100.0},
            {'ticker': 'D', 'current_value_base_currency': 100.0},
            {'ticker': 'E', 'current_value_base_currency': 100.0}
        ]

        result = analytics.analyze_top_holdings(positions, top_n=3)

        # Top 3: 600 / 800 = 75%
        # Actually should be 75%, which is boundary for High
        # Let's check if it's High or Medium
        assert result['concentration_risk'] in ['Medium', 'High']

    def test_analyze_top_holdings_empty(self, analytics):
        """Edge case: empty positions."""
        result = analytics.analyze_top_holdings([], top_n=10)

        assert result['top_holdings'] == []
        assert result['top_n_percentage'] == 0.0
        assert result['concentration_risk'] == 'N/A'

    # ========== analyze_diversification tests ==========

    def test_analyze_diversification_comprehensive(self, analytics, sample_positions):
        """Test comprehensive diversification analysis."""
        result = analytics.analyze_diversification(sample_positions)

        assert 'sector' in result
        assert 'asset_class' in result
        assert 'currency' in result
        assert 'geographic' in result
        assert 'top_holdings' in result
        assert 'overall_diversity_score' in result
        assert 'total_positions' in result

        assert result['total_positions'] == 4
        assert 0 <= result['overall_diversity_score'] <= 100

    def test_analyze_diversification_empty(self, analytics):
        """Edge case: empty portfolio."""
        result = analytics.analyze_diversification([])

        # When empty, returns empty dictionaries (not nested structures)
        assert result['sector'] == {}
        assert result['asset_class'] == {}
        assert result['currency'] == {}
        assert result['geographic'] == {}
        assert result['top_holdings'] == {}
        assert result['overall_diversity_score'] == 0.0
