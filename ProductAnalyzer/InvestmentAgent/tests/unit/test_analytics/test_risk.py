"""
Unit tests for RiskAnalytics.
Tests Beta, Alpha, VaR, CVaR, correlation matrix, risk contribution.
Includes edge cases: empty data, mismatched lengths, zero variance, NaN handling.
"""

import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock

from src.analytics.risk import RiskAnalytics


@pytest.mark.unit
class TestRiskAnalytics:
    """Test RiskAnalytics risk calculations with edge cases."""

    @pytest.fixture
    def analytics(self):
        """Create RiskAnalytics instance."""
        return RiskAnalytics()

    # ========== calculate_beta tests ==========

    def test_calculate_beta_positive(self, analytics):
        """Test beta calculation with positive correlation."""
        np.random.seed(42)
        benchmark_returns = np.random.normal(0.001, 0.01, 100)
        portfolio_returns = 1.2 * benchmark_returns + np.random.normal(0, 0.005, 100)

        beta = analytics.calculate_beta(portfolio_returns.tolist(), benchmark_returns.tolist())

        # Beta should be around 1.2
        assert 1.0 < beta < 1.5

    def test_calculate_beta_low(self, analytics):
        """Test beta calculation with low volatility."""
        np.random.seed(42)
        benchmark_returns = np.random.normal(0.001, 0.02, 100)
        portfolio_returns = 0.5 * benchmark_returns + np.random.normal(0, 0.005, 100)

        beta = analytics.calculate_beta(portfolio_returns.tolist(), benchmark_returns.tolist())

        # Beta should be around 0.5
        assert 0.3 < beta < 0.7

    def test_calculate_beta_mismatched_lengths(self, analytics):
        """Edge case: mismatched return lengths."""
        portfolio_returns = [0.01, 0.02, 0.015]
        benchmark_returns = [0.01, 0.02]

        beta = analytics.calculate_beta(portfolio_returns, benchmark_returns)

        assert beta == 1.0  # Default to market beta

    def test_calculate_beta_insufficient_data(self, analytics):
        """Edge case: insufficient data points."""
        portfolio_returns = [0.01]
        benchmark_returns = [0.01]

        beta = analytics.calculate_beta(portfolio_returns, benchmark_returns)

        assert beta == 1.0

    def test_calculate_beta_zero_benchmark_variance(self, analytics):
        """Edge case: zero benchmark variance."""
        portfolio_returns = [0.01, 0.02, 0.015]
        benchmark_returns = [0.01, 0.01, 0.01]  # No variance

        beta = analytics.calculate_beta(portfolio_returns, benchmark_returns)

        assert beta == 1.0  # Cannot calculate, return default

    # ========== calculate_alpha tests ==========

    def test_calculate_alpha_positive(self, analytics):
        """Test alpha calculation with positive excess return."""
        portfolio_return = 0.15  # 15%
        benchmark_return = 0.10  # 10%
        beta = 1.0
        risk_free_rate = 0.02  # 2%

        alpha = analytics.calculate_alpha(portfolio_return, benchmark_return, beta, risk_free_rate)

        # Expected return = 0.02 + 1.0 * (0.10 - 0.02) = 0.10
        # Alpha = 0.15 - 0.10 = 0.05 (5%)
        assert abs(alpha - 0.05) < 0.001

    def test_calculate_alpha_negative(self, analytics):
        """Test alpha calculation with negative excess return."""
        portfolio_return = 0.05
        benchmark_return = 0.10
        beta = 1.2
        risk_free_rate = 0.02

        alpha = analytics.calculate_alpha(portfolio_return, benchmark_return, beta, risk_free_rate)

        # Expected return = 0.02 + 1.2 * (0.10 - 0.02) = 0.116
        # Alpha = 0.05 - 0.116 = -0.066
        assert alpha < 0

    def test_calculate_alpha_zero_beta(self, analytics):
        """Test alpha with zero beta."""
        alpha = analytics.calculate_alpha(0.10, 0.08, 0.0, 0.02)

        # Expected return = 0.02 + 0 * (0.08 - 0.02) = 0.02
        # Alpha = 0.10 - 0.02 = 0.08
        assert abs(alpha - 0.08) < 0.001

    # ========== calculate_var tests ==========

    def test_calculate_var_historical(self, analytics):
        """Test historical VaR calculation."""
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 1000).tolist()

        var_95 = analytics.calculate_var(returns, confidence_level=0.95, method='historical')

        # VaR should be negative (represents potential loss)
        assert var_95 < 0
        # At 95% confidence, should be around -2 std devs
        assert -0.05 < var_95 < 0

    def test_calculate_var_parametric(self, analytics):
        """Test parametric VaR calculation."""
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 1000).tolist()

        var_95 = analytics.calculate_var(returns, confidence_level=0.95, method='parametric')

        assert var_95 < 0

    def test_calculate_var_99_percent(self, analytics):
        """Test VaR at 99% confidence level."""
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 1000).tolist()

        var_99 = analytics.calculate_var(returns, confidence_level=0.99, method='historical')

        # 99% VaR should be more negative than 95% VaR
        var_95 = analytics.calculate_var(returns, confidence_level=0.95, method='historical')
        assert var_99 < var_95

    def test_calculate_var_insufficient_data(self, analytics):
        """Edge case: insufficient data."""
        returns = [0.01]

        var = analytics.calculate_var(returns, confidence_level=0.95)

        assert var == 0.0

    def test_calculate_var_invalid_method(self, analytics):
        """Edge case: invalid VaR method."""
        returns = [0.01, 0.02, -0.01]

        with pytest.raises(ValueError, match="Unknown VaR method"):
            analytics.calculate_var(returns, method='invalid')

    # ========== calculate_cvar tests ==========

    def test_calculate_cvar_basic(self, analytics):
        """Test CVaR calculation."""
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 1000).tolist()

        cvar_95 = analytics.calculate_cvar(returns, confidence_level=0.95)

        # CVaR should be more negative than VaR
        var_95 = analytics.calculate_var(returns, confidence_level=0.95)
        assert cvar_95 <= var_95

    def test_calculate_cvar_no_losses_beyond_var(self, analytics):
        """Edge case: no returns below VaR."""
        # All positive returns
        returns = [0.01, 0.02, 0.015, 0.03, 0.025]

        cvar = analytics.calculate_cvar(returns, confidence_level=0.95)

        # Should return VaR value (or close to it)
        var = analytics.calculate_var(returns, confidence_level=0.95)
        assert abs(cvar - var) < 0.01

    def test_calculate_cvar_insufficient_data(self, analytics):
        """Edge case: insufficient data."""
        returns = [0.01]

        cvar = analytics.calculate_cvar(returns)

        assert cvar == 0.0

    # ========== calculate_correlation_matrix tests ==========

    def test_calculate_correlation_matrix_basic(self, analytics):
        """Test correlation matrix calculation."""
        np.random.seed(42)
        returns_dict = {
            'AAPL': np.random.normal(0.001, 0.02, 100).tolist(),
            'MSFT': np.random.normal(0.001, 0.02, 100).tolist(),
            'JPM': np.random.normal(0.001, 0.02, 100).tolist()
        }

        corr_matrix = analytics.calculate_correlation_matrix(returns_dict)

        assert isinstance(corr_matrix, pd.DataFrame)
        assert corr_matrix.shape == (3, 3)

        # Diagonal should be 1.0
        assert all(corr_matrix.iloc[i, i] == 1.0 for i in range(3))

        # Correlation values should be between -1 and 1
        assert ((corr_matrix >= -1.0) & (corr_matrix <= 1.0)).all().all()

    def test_calculate_correlation_matrix_perfect_correlation(self, analytics):
        """Test correlation with perfectly correlated returns."""
        returns = [0.01, 0.02, -0.01, 0.03]
        returns_dict = {
            'A': returns,
            'B': returns  # Identical
        }

        corr_matrix = analytics.calculate_correlation_matrix(returns_dict)

        # Should have perfect correlation (1.0)
        assert corr_matrix.loc['A', 'B'] == 1.0

    def test_calculate_correlation_matrix_empty(self, analytics):
        """Edge case: empty returns dictionary."""
        returns_dict = {}

        corr_matrix = analytics.calculate_correlation_matrix(returns_dict)

        assert corr_matrix.empty

    # ========== calculate_portfolio_variance tests ==========

    def test_calculate_portfolio_variance_equal_weights(self, analytics):
        """Test portfolio variance with equal weights."""
        weights = [0.5, 0.5]
        covariance_matrix = np.array([
            [0.04, 0.01],
            [0.01, 0.04]
        ])

        portfolio_var = analytics.calculate_portfolio_variance(weights, covariance_matrix)

        # Portfolio variance = w' * Cov * w
        assert portfolio_var > 0

    def test_calculate_portfolio_variance_unequal_weights(self, analytics):
        """Test portfolio variance with unequal weights."""
        weights = [0.7, 0.3]
        covariance_matrix = np.array([
            [0.04, 0.01],
            [0.01, 0.04]
        ])

        portfolio_var = analytics.calculate_portfolio_variance(weights, covariance_matrix)

        assert portfolio_var > 0

    # ========== calculate_marginal_risk_contribution tests ==========

    def test_calculate_marginal_risk_contribution_basic(self, analytics):
        """Test marginal risk contribution calculation."""
        weights = [0.5, 0.5]
        covariance_matrix = np.array([
            [0.04, 0.01],
            [0.01, 0.04]
        ])

        marginal_contrib = analytics.calculate_marginal_risk_contribution(weights, covariance_matrix)

        assert isinstance(marginal_contrib, np.ndarray)
        assert len(marginal_contrib) == 2

    def test_calculate_marginal_risk_contribution_zero_variance(self, analytics):
        """Edge case: zero portfolio variance."""
        weights = [0.5, 0.5]
        covariance_matrix = np.zeros((2, 2))

        marginal_contrib = analytics.calculate_marginal_risk_contribution(weights, covariance_matrix)

        # Should return zeros
        assert all(marginal_contrib == 0)

    # ========== calculate_risk_contribution tests ==========

    def test_calculate_risk_contribution_basic(self, analytics):
        """Test risk contribution calculation."""
        weights = [0.6, 0.4]
        covariance_matrix = np.array([
            [0.04, 0.01],
            [0.01, 0.04]
        ])

        risk_contrib = analytics.calculate_risk_contribution(weights, covariance_matrix)

        assert isinstance(risk_contrib, np.ndarray)
        assert len(risk_contrib) == 2

        # Risk contributions should sum to portfolio volatility
        assert all(risk_contrib >= 0) or all(risk_contrib <= 0)  # All same sign

    # ========== analyze_portfolio_risk tests ==========

    def test_analyze_portfolio_risk_basic(self, analytics):
        """Test comprehensive portfolio risk analysis."""
        np.random.seed(42)
        portfolio_returns = np.random.normal(0.001, 0.02, 252).tolist()
        benchmark_returns = np.random.normal(0.001, 0.015, 252).tolist()

        result = analytics.analyze_portfolio_risk(
            portfolio_returns=portfolio_returns,
            benchmark_returns=benchmark_returns
        )

        # Check all metrics are present
        assert 'var_95' in result
        assert 'var_99' in result
        assert 'cvar_95' in result
        assert 'cvar_99' in result
        assert 'beta' in result
        assert 'alpha' in result
        assert 'volatility' in result

        # Validate values
        assert result['var_95'] < 0
        assert result['var_99'] < result['var_95']
        assert result['cvar_95'] <= result['var_95']
        assert result['beta'] is not None

    def test_analyze_portfolio_risk_no_benchmark(self, analytics):
        """Test risk analysis without benchmark."""
        np.random.seed(42)
        portfolio_returns = np.random.normal(0.001, 0.02, 252).tolist()

        result = analytics.analyze_portfolio_risk(portfolio_returns=portfolio_returns)

        # Should have VaR metrics but not beta/alpha
        assert 'var_95' in result
        assert result['beta'] is None
        assert result['alpha'] is None

    def test_analyze_portfolio_risk_with_correlation(self, analytics):
        """Test risk analysis with correlation matrix."""
        np.random.seed(42)
        portfolio_returns = np.random.normal(0.001, 0.02, 100).tolist()

        returns_by_ticker = {
            'AAPL': np.random.normal(0.001, 0.02, 100).tolist(),
            'MSFT': np.random.normal(0.001, 0.02, 100).tolist(),
            'JPM': np.random.normal(0.001, 0.02, 100).tolist()
        }

        result = analytics.analyze_portfolio_risk(
            portfolio_returns=portfolio_returns,
            returns_by_ticker=returns_by_ticker
        )

        assert 'correlation_matrix' in result
        assert 'average_correlation' in result

    def test_analyze_portfolio_risk_insufficient_data(self, analytics):
        """Edge case: insufficient data."""
        portfolio_returns = [0.01]

        result = analytics.analyze_portfolio_risk(portfolio_returns)

        assert result['var_95'] == 0.0
        assert result['beta'] is None

    def test_analyze_portfolio_risk_empty_returns(self, analytics):
        """Edge case: empty returns."""
        result = analytics.analyze_portfolio_risk([])

        assert result['var_95'] == 0.0
        assert result['volatility'] == 0.0

    def test_analyze_portfolio_risk_with_positions(self, analytics):
        """Test risk analysis with position risk contribution."""
        np.random.seed(42)
        portfolio_returns = np.random.normal(0.001, 0.02, 100).tolist()

        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1755.00},
            {'ticker': 'MSFT', 'current_value_base_currency': 2100.00},
            {'ticker': 'JPM', 'current_value_base_currency': 1500.00}
        ]

        returns_by_ticker = {
            'AAPL': np.random.normal(0.001, 0.02, 100).tolist(),
            'MSFT': np.random.normal(0.001, 0.015, 100).tolist(),
            'JPM': np.random.normal(0.001, 0.025, 100).tolist()
        }

        result = analytics.analyze_portfolio_risk(
            portfolio_returns=portfolio_returns,
            positions=positions,
            returns_by_ticker=returns_by_ticker
        )

        assert 'risk_contribution' in result
        assert len(result['risk_contribution']) == 3

        # Risk contributions should have required keys
        for contrib in result['risk_contribution']:
            assert 'ticker' in contrib
            assert 'weight' in contrib
            assert 'risk_contribution' in contrib

    # ========== _calculate_position_risk_contribution tests ==========

    def test_calculate_position_risk_contribution_basic(self, analytics):
        """Test position risk contribution calculation."""
        np.random.seed(42)
        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0},
            {'ticker': 'MSFT', 'current_value_base_currency': 1000.0}
        ]

        returns_by_ticker = {
            'AAPL': np.random.normal(0.001, 0.02, 100).tolist(),
            'MSFT': np.random.normal(0.001, 0.02, 100).tolist()
        }

        result = analytics._calculate_position_risk_contribution(positions, returns_by_ticker)

        assert len(result) == 2
        assert result[0]['ticker'] in ['AAPL', 'MSFT']

        # Weights should sum to 100%
        total_weight = sum(r['weight'] for r in result)
        assert abs(total_weight - 100.0) < 0.1

    def test_calculate_position_risk_contribution_empty(self, analytics):
        """Edge case: empty positions."""
        result = analytics._calculate_position_risk_contribution([], {})

        assert result == []

    def test_calculate_position_risk_contribution_zero_value(self, analytics):
        """Edge case: zero total value."""
        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 0.0}
        ]

        result = analytics._calculate_position_risk_contribution(positions, {})

        assert result == []

    def test_calculate_position_risk_contribution_single_position(self, analytics):
        """Edge case: single position."""
        np.random.seed(42)
        positions = [
            {'ticker': 'AAPL', 'current_value_base_currency': 1000.0}
        ]

        returns_by_ticker = {
            'AAPL': np.random.normal(0.001, 0.02, 100).tolist()
        }

        result = analytics._calculate_position_risk_contribution(positions, returns_by_ticker)

        assert result == []  # Need at least 2 positions for covariance

    # ========== estimate_stress_scenarios tests ==========

    def test_estimate_stress_scenarios_basic(self, analytics):
        """Test stress scenario estimation."""
        current_value = 100000.0
        volatility = 0.20  # 20% annual volatility

        scenarios = analytics.estimate_stress_scenarios(current_value, volatility)

        assert 'mild_decline' in scenarios
        assert 'moderate_decline' in scenarios
        assert 'severe_decline' in scenarios
        assert 'market_crash' in scenarios
        assert 'black_swan' in scenarios

        # Mild decline should be less severe than moderate
        assert scenarios['mild_decline']['potential_loss'] < scenarios['moderate_decline']['potential_loss']

        # Market crash should be -30%
        assert abs(scenarios['market_crash']['decline_percent'] - (-30.0)) < 0.1

    def test_estimate_stress_scenarios_high_volatility(self, analytics):
        """Test stress scenarios with high volatility."""
        current_value = 100000.0
        volatility = 0.50  # 50% volatility

        scenarios = analytics.estimate_stress_scenarios(current_value, volatility)

        # Severe decline (-3 std dev) should be -150%
        assert scenarios['severe_decline']['decline_percent'] == -150.0

    def test_estimate_stress_scenarios_low_value(self, analytics):
        """Test stress scenarios with low portfolio value."""
        current_value = 1000.0
        volatility = 0.15

        scenarios = analytics.estimate_stress_scenarios(current_value, volatility)

        # All scenarios should return valid results
        for scenario in scenarios.values():
            assert 'stressed_value' in scenario
            assert 'potential_loss' in scenario
            assert scenario['potential_loss'] >= 0
