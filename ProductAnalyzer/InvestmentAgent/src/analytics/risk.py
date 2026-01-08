"""
Risk Analytics - Portfolio risk metrics and correlation analysis.
Calculates Beta, VaR, CVaR, correlation matrix, and risk contribution.
"""

from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats
from loguru import logger


class RiskAnalytics:
    """
    Analyzes portfolio risk using various metrics.
    Calculates Beta, Value at Risk, correlation, and risk contribution.
    """

    def __init__(self):
        """Initialize risk analytics."""
        logger.info("Risk analytics initialized")

    def calculate_beta(
        self,
        portfolio_returns: List[float],
        benchmark_returns: List[float]
    ) -> float:
        """
        Calculate portfolio Beta (systematic risk vs benchmark).
        Beta = Cov(portfolio, benchmark) / Var(benchmark)

        Args:
            portfolio_returns: List of portfolio returns
            benchmark_returns: List of benchmark returns (same length)

        Returns:
            Beta coefficient
        """
        if len(portfolio_returns) != len(benchmark_returns) or len(portfolio_returns) < 2:
            return 1.0  # Default to market beta

        portfolio = np.array(portfolio_returns)
        benchmark = np.array(benchmark_returns)

        # Calculate covariance and variance
        covariance = np.cov(portfolio, benchmark)[0, 1]
        benchmark_variance = np.var(benchmark, ddof=1)

        if benchmark_variance == 0:
            return 1.0

        beta = covariance / benchmark_variance

        return float(beta)

    def calculate_alpha(
        self,
        portfolio_return: float,
        benchmark_return: float,
        beta: float,
        risk_free_rate: float = 0.02
    ) -> float:
        """
        Calculate Jensen's Alpha (excess return over expected return).
        Alpha = Portfolio_Return - [Risk_Free_Rate + Beta * (Benchmark_Return - Risk_Free_Rate)]

        Args:
            portfolio_return: Annual portfolio return
            benchmark_return: Annual benchmark return
            beta: Portfolio beta
            risk_free_rate: Annual risk-free rate

        Returns:
            Alpha (excess return)
        """
        expected_return = risk_free_rate + beta * (benchmark_return - risk_free_rate)
        alpha = portfolio_return - expected_return

        return alpha

    def calculate_var(
        self,
        returns: List[float],
        confidence_level: float = 0.95,
        method: str = 'historical'
    ) -> float:
        """
        Calculate Value at Risk (VaR).

        Args:
            returns: List of historical returns
            confidence_level: Confidence level (e.g., 0.95 for 95%)
            method: 'historical' or 'parametric'

        Returns:
            VaR as decimal (negative number representing potential loss)
        """
        if len(returns) < 2:
            return 0.0

        returns_array = np.array(returns)

        if method == 'historical':
            # Historical VaR: percentile of historical returns
            var = np.percentile(returns_array, (1 - confidence_level) * 100)
        elif method == 'parametric':
            # Parametric VaR: assumes normal distribution
            mean = np.mean(returns_array)
            std = np.std(returns_array, ddof=1)
            z_score = stats.norm.ppf(1 - confidence_level)
            var = mean + z_score * std
        else:
            raise ValueError(f"Unknown VaR method: {method}")

        return float(var)

    def calculate_cvar(
        self,
        returns: List[float],
        confidence_level: float = 0.95
    ) -> float:
        """
        Calculate Conditional Value at Risk (CVaR / Expected Shortfall).
        Average of losses beyond VaR.

        Args:
            returns: List of historical returns
            confidence_level: Confidence level

        Returns:
            CVaR as decimal
        """
        if len(returns) < 2:
            return 0.0

        returns_array = np.array(returns)

        # Calculate VaR
        var = self.calculate_var(returns, confidence_level, method='historical')

        # CVaR: average of returns below VaR
        losses_beyond_var = returns_array[returns_array <= var]

        if len(losses_beyond_var) == 0:
            return var

        cvar = np.mean(losses_beyond_var)

        return float(cvar)

    def calculate_correlation_matrix(
        self,
        returns_dict: Dict[str, List[float]]
    ) -> pd.DataFrame:
        """
        Calculate correlation matrix between assets.

        Args:
            returns_dict: Dictionary mapping ticker to returns list

        Returns:
            Pandas DataFrame with correlation matrix
        """
        if not returns_dict:
            return pd.DataFrame()

        # Convert to DataFrame
        df = pd.DataFrame(returns_dict)

        # Calculate correlation
        correlation_matrix = df.corr()

        return correlation_matrix

    def calculate_portfolio_variance(
        self,
        weights: List[float],
        covariance_matrix: np.ndarray
    ) -> float:
        """
        Calculate portfolio variance given weights and covariance matrix.

        Args:
            weights: List of portfolio weights
            covariance_matrix: Covariance matrix of returns

        Returns:
            Portfolio variance
        """
        weights_array = np.array(weights)
        portfolio_var = np.dot(weights_array.T, np.dot(covariance_matrix, weights_array))

        return float(portfolio_var)

    def calculate_marginal_risk_contribution(
        self,
        weights: List[float],
        covariance_matrix: np.ndarray
    ) -> np.ndarray:
        """
        Calculate marginal risk contribution for each position.

        Args:
            weights: Portfolio weights
            covariance_matrix: Covariance matrix

        Returns:
            Array of marginal risk contributions
        """
        weights_array = np.array(weights)
        portfolio_variance = self.calculate_portfolio_variance(weights, covariance_matrix)

        if portfolio_variance == 0:
            return np.zeros(len(weights))

        portfolio_std = np.sqrt(portfolio_variance)

        # Marginal contribution = (Cov * weights) / portfolio_std
        marginal_contribution = np.dot(covariance_matrix, weights_array) / portfolio_std

        return marginal_contribution

    def calculate_risk_contribution(
        self,
        weights: List[float],
        covariance_matrix: np.ndarray
    ) -> np.ndarray:
        """
        Calculate total risk contribution for each position.

        Args:
            weights: Portfolio weights
            covariance_matrix: Covariance matrix

        Returns:
            Array of risk contributions
        """
        weights_array = np.array(weights)
        marginal_contrib = self.calculate_marginal_risk_contribution(weights, covariance_matrix)

        # Total contribution = weight * marginal contribution
        risk_contribution = weights_array * marginal_contrib

        return risk_contribution

    def analyze_portfolio_risk(
        self,
        portfolio_returns: List[float],
        benchmark_returns: Optional[List[float]] = None,
        positions: Optional[List[Dict[str, Any]]] = None,
        returns_by_ticker: Optional[Dict[str, List[float]]] = None
    ) -> Dict[str, Any]:
        """
        Comprehensive portfolio risk analysis.

        Args:
            portfolio_returns: Historical portfolio returns
            benchmark_returns: Historical benchmark returns (optional)
            positions: List of current positions (optional, for risk contribution)
            returns_by_ticker: Dictionary of returns by ticker (optional)

        Returns:
            Dictionary with all risk metrics
        """
        logger.info("Running comprehensive risk analysis")

        if not portfolio_returns or len(portfolio_returns) < 2:
            return {
                'var_95': 0.0,
                'var_99': 0.0,
                'cvar_95': 0.0,
                'cvar_99': 0.0,
                'beta': None,
                'alpha': None,
                'volatility': 0.0
            }

        result = {}

        # Value at Risk
        result['var_95'] = self.calculate_var(portfolio_returns, confidence_level=0.95)
        result['var_95_percent'] = result['var_95'] * 100
        result['var_99'] = self.calculate_var(portfolio_returns, confidence_level=0.99)
        result['var_99_percent'] = result['var_99'] * 100

        # Conditional VaR
        result['cvar_95'] = self.calculate_cvar(portfolio_returns, confidence_level=0.95)
        result['cvar_95_percent'] = result['cvar_95'] * 100
        result['cvar_99'] = self.calculate_cvar(portfolio_returns, confidence_level=0.99)
        result['cvar_99_percent'] = result['cvar_99'] * 100

        # Volatility
        returns_array = np.array(portfolio_returns)
        result['volatility'] = float(np.std(returns_array, ddof=1))
        result['volatility_percent'] = result['volatility'] * 100

        # Beta and Alpha (if benchmark provided)
        if benchmark_returns and len(benchmark_returns) == len(portfolio_returns):
            beta = self.calculate_beta(portfolio_returns, benchmark_returns)
            result['beta'] = beta

            # Calculate alpha (using annualized returns)
            portfolio_annual_return = np.mean(portfolio_returns) * 252  # Daily to annual
            benchmark_annual_return = np.mean(benchmark_returns) * 252
            alpha = self.calculate_alpha(portfolio_annual_return, benchmark_annual_return, beta)
            result['alpha'] = alpha
            result['alpha_percent'] = alpha * 100
        else:
            result['beta'] = None
            result['alpha'] = None

        # Correlation matrix (if returns by ticker provided)
        if returns_by_ticker and len(returns_by_ticker) > 1:
            correlation_matrix = self.calculate_correlation_matrix(returns_by_ticker)
            result['correlation_matrix'] = correlation_matrix.to_dict()

            # Average correlation
            # Get upper triangle values (excluding diagonal)
            mask = np.triu(np.ones_like(correlation_matrix, dtype=bool), k=1)
            upper_triangle = correlation_matrix.where(mask)
            avg_correlation = upper_triangle.stack().mean()
            result['average_correlation'] = float(avg_correlation) if not np.isnan(avg_correlation) else 0.0

        # Risk contribution (if positions and returns provided)
        if positions and returns_by_ticker:
            result['risk_contribution'] = self._calculate_position_risk_contribution(
                positions,
                returns_by_ticker
            )

        logger.success(f"Risk analysis complete: VaR(95%)={result['var_95_percent']:.2f}%")

        return result

    def _calculate_position_risk_contribution(
        self,
        positions: List[Dict[str, Any]],
        returns_by_ticker: Dict[str, List[float]]
    ) -> List[Dict[str, Any]]:
        """
        Calculate risk contribution for each position.

        Args:
            positions: List of positions
            returns_by_ticker: Returns by ticker

        Returns:
            List of risk contribution dictionaries
        """
        # Calculate total value
        total_value = sum(p.get('current_value_base_currency', 0) for p in positions)

        if total_value == 0:
            return []

        # Build weights and covariance matrix
        tickers = []
        weights = []

        for position in positions:
            ticker = position.get('ticker')
            if ticker in returns_by_ticker:
                tickers.append(ticker)
                weight = position.get('current_value_base_currency', 0) / total_value
                weights.append(weight)

        if len(tickers) < 2:
            return []

        # Create returns DataFrame
        returns_df = pd.DataFrame({
            ticker: returns_by_ticker[ticker]
            for ticker in tickers
            if ticker in returns_by_ticker
        })

        # Calculate covariance matrix
        cov_matrix = returns_df.cov().values

        # Calculate risk contributions
        risk_contribs = self.calculate_risk_contribution(weights, cov_matrix)

        # Format results
        risk_contribution_list = []
        for i, ticker in enumerate(tickers):
            risk_contribution_list.append({
                'ticker': ticker,
                'weight': weights[i] * 100,
                'risk_contribution': float(risk_contribs[i]) * 100,
                'risk_contribution_percent': (float(risk_contribs[i]) / sum(risk_contribs)) * 100 if sum(risk_contribs) > 0 else 0
            })

        # Sort by risk contribution
        risk_contribution_list.sort(key=lambda x: x['risk_contribution_percent'], reverse=True)

        return risk_contribution_list

    def estimate_stress_scenarios(
        self,
        current_value: float,
        volatility: float
    ) -> Dict[str, Any]:
        """
        Estimate portfolio value under stress scenarios.

        Args:
            current_value: Current portfolio value
            volatility: Portfolio volatility (annualized)

        Returns:
            Dictionary with stress scenario values
        """
        # Scenarios: mild, moderate, severe, extreme
        scenarios = {
            'mild_decline': -1.0 * volatility,      # -1 std dev
            'moderate_decline': -2.0 * volatility,  # -2 std dev
            'severe_decline': -3.0 * volatility,    # -3 std dev
            'market_crash': -0.30,                  # -30% (like 2008)
            'black_swan': -0.50                     # -50% (extreme)
        }

        stress_results = {}
        for scenario_name, decline_pct in scenarios.items():
            stressed_value = current_value * (1 + decline_pct)
            loss = current_value - stressed_value

            stress_results[scenario_name] = {
                'decline_percent': decline_pct * 100,
                'stressed_value': stressed_value,
                'potential_loss': loss
            }

        return stress_results
