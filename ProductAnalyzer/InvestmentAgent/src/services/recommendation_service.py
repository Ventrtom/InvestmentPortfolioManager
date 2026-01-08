"""
LLM-based recommendation service.

Provides investment recommendations based on:
- Portfolio analysis
- Market conditions
- User strategy
- Risk metrics
"""

from typing import List, Dict, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from ..utils.logging_config import setup_logging
from ..config.settings import get_settings

logger = setup_logging()
settings = get_settings()


class RecommendationService:
    """Generate LLM-based investment recommendations."""

    def __init__(self):
        """Initialize recommendation service."""
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=0.7,  # Higher temperature for creative recommendations
            api_key=settings.openai_api_key
        )
        logger.info("RecommendationService initialized")

    def generate_recommendations(
        self,
        portfolio_summary: Dict,
        analysis_results: Dict,
        market_news: Optional[List[Dict]] = None,
        user_strategy: str = "balanced"
    ) -> List[Dict]:
        """
        Generate investment recommendations.

        Args:
            portfolio_summary: Current portfolio summary
            analysis_results: Performance, diversification, and risk analysis
            market_news: Recent market news articles
            user_strategy: Investment strategy (conservative, balanced, aggressive)

        Returns:
            List of recommendation dictionaries with ticker, action, reasoning
        """
        logger.info("Generating investment recommendations")

        # Prepare context for LLM
        context = self._prepare_context(
            portfolio_summary,
            analysis_results,
            market_news,
            user_strategy
        )

        # Create prompt
        system_prompt = self._create_system_prompt(user_strategy)
        user_prompt = self._create_user_prompt(context)

        # Get LLM response
        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]

            response = self.llm.invoke(messages)
            recommendations = self._parse_recommendations(response.content)

            logger.info(f"Generated {len(recommendations)} recommendations")
            return recommendations

        except Exception as e:
            logger.error(f"Failed to generate recommendations: {e}")
            return []

    def _prepare_context(
        self,
        portfolio_summary: Dict,
        analysis_results: Dict,
        market_news: Optional[List[Dict]],
        user_strategy: str
    ) -> Dict:
        """Prepare context dictionary for LLM."""
        context = {
            'portfolio': {
                'total_value': portfolio_summary.get('total_value', 0),
                'total_positions': portfolio_summary.get('total_positions', 0),
                'total_return': portfolio_summary.get('total_unrealized_gain_percent', 0),
                'positions': portfolio_summary.get('positions', [])
            },
            'performance': analysis_results.get('performance', {}),
            'diversification': analysis_results.get('diversification', {}),
            'risk': analysis_results.get('risk', {}),
            'strategy': user_strategy,
            'news': market_news[:5] if market_news else []  # Top 5 news items
        }

        return context

    def _create_system_prompt(self, user_strategy: str) -> str:
        """Create system prompt for LLM."""
        return f"""You are an expert investment advisor analyzing a portfolio.

User's Investment Strategy: {user_strategy}

Your task is to provide actionable investment recommendations based on:
1. Current portfolio composition and performance
2. Diversification and risk metrics
3. Recent market conditions
4. User's investment strategy

For each recommendation, specify:
- Ticker symbol
- Action (BUY, SELL, or HOLD)
- Clear reasoning (2-3 sentences)
- Confidence level (0.0-1.0)

Guidelines:
- {self._get_strategy_guidelines(user_strategy)}
- Consider sector concentration risks
- Recommend rebalancing if portfolio is too concentrated
- Be specific and actionable
- Limit to 3-5 SELL recommendations, 5-7 HOLD recommendations, and 2-3 BUY recommendations

Format each recommendation as:
TICKER: [ticker symbol]
ACTION: [BUY/SELL/HOLD]
REASONING: [clear explanation]
CONFIDENCE: [0.0-1.0]
---
"""

    def _get_strategy_guidelines(self, strategy: str) -> str:
        """Get strategy-specific guidelines."""
        guidelines = {
            'conservative': 'Prioritize stability, low volatility, and capital preservation. Favor established companies and ETFs.',
            'balanced': 'Balance growth and stability. Mix of growth stocks, value stocks, and ETFs.',
            'aggressive': 'Focus on growth potential. Accept higher volatility for higher returns.'
        }
        return guidelines.get(strategy, guidelines['balanced'])

    def _create_user_prompt(self, context: Dict) -> str:
        """Create user prompt with portfolio context."""
        # Build portfolio overview
        portfolio = context['portfolio']
        positions_summary = "\n".join([
            f"- {p['ticker']}: {p.get('quantity', 0):.2f} shares, "
            f"Value: ${p.get('current_value_base_currency', 0):,.2f}, "
            f"Return: {p.get('unrealized_gain_percent', 0):+.2f}%, "
            f"Sector: {p.get('sector', 'Unknown')}"
            for p in portfolio['positions'][:15]  # Top 15 positions
        ])

        # Build performance summary
        performance = context['performance']
        perf_summary = f"""
Total Return: {performance.get('total_return_percent', 0):+.2f}%
Volatility: {performance.get('volatility', 0):.2f}%
Sharpe Ratio: {performance.get('sharpe_ratio', 0):.2f}
Max Drawdown: {performance.get('max_drawdown_percent', 0):.2f}%
"""

        # Build diversification summary
        diversification = context['diversification']
        sector_allocation = diversification.get('sector_allocation', {})
        sector_summary = "\n".join([
            f"- {sector}: {allocation:.1f}%"
            for sector, allocation in sorted(
                sector_allocation.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]  # Top 5 sectors
        ]) if sector_allocation else "N/A"

        # Build risk summary
        risk = context['risk']
        risk_summary = f"""
Portfolio Beta: {risk.get('portfolio_beta', 0):.2f}
Value at Risk (95%): ${risk.get('var_95', 0):,.2f}
"""

        # Build news summary
        news_summary = "\n".join([
            f"- {news.get('title', 'No title')}"
            for news in context['news']
        ]) if context['news'] else "No recent news available"

        # Combine into full prompt
        prompt = f"""
Please analyze this portfolio and provide investment recommendations.

## Portfolio Overview
Total Value: ${portfolio['total_value']:,.2f}
Number of Positions: {portfolio['total_positions']}
Overall Return: {portfolio['total_return']:+.2f}%

## Current Holdings
{positions_summary}

## Performance Metrics
{perf_summary}

## Diversification
Top Sectors:
{sector_summary}

## Risk Metrics
{risk_summary}

## Recent Market News
{news_summary}

Based on this information and the user's {context['strategy']} strategy, provide specific recommendations for:
1. Which positions to SELL (if any are overweight, underperforming, or risky)
2. Which positions to HOLD (and why)
3. Which new positions to BUY (to improve diversification or capitalize on opportunities)
"""

        return prompt

    def _parse_recommendations(self, llm_response: str) -> List[Dict]:
        """
        Parse LLM response into structured recommendations.

        Args:
            llm_response: Raw LLM response text

        Returns:
            List of recommendation dictionaries
        """
        recommendations = []

        # Split by recommendation separator
        sections = llm_response.split('---')

        for section in sections:
            section = section.strip()
            if not section:
                continue

            # Extract fields
            ticker = None
            action = None
            reasoning = None
            confidence = 0.75  # Default confidence

            for line in section.split('\n'):
                line = line.strip()
                if line.startswith('TICKER:'):
                    ticker = line.replace('TICKER:', '').strip()
                elif line.startswith('ACTION:'):
                    action = line.replace('ACTION:', '').strip().upper()
                elif line.startswith('REASONING:'):
                    reasoning = line.replace('REASONING:', '').strip()
                elif line.startswith('CONFIDENCE:'):
                    try:
                        confidence = float(line.replace('CONFIDENCE:', '').strip())
                    except ValueError:
                        confidence = 0.75

            # Validate and add recommendation
            if ticker and action in ['BUY', 'SELL', 'HOLD'] and reasoning:
                recommendations.append({
                    'ticker': ticker,
                    'action': action,
                    'reasoning': reasoning,
                    'confidence': confidence
                })

        return recommendations

    def generate_strategy_assessment(
        self,
        portfolio_summary: Dict,
        analysis_results: Dict,
        user_strategy: str = "balanced"
    ) -> str:
        """
        Generate overall strategy assessment.

        Args:
            portfolio_summary: Portfolio summary
            analysis_results: Analysis results
            user_strategy: User's strategy

        Returns:
            Assessment text
        """
        logger.info("Generating strategy assessment")

        try:
            system_prompt = f"""You are an expert investment advisor assessing portfolio alignment with strategy.

User's Strategy: {user_strategy}

Provide a brief (3-4 sentences) assessment of how well the current portfolio aligns with this strategy.
Focus on:
- Overall risk level appropriateness
- Diversification adequacy
- Performance relative to strategy goals
- Key adjustments needed
"""

            # Prepare summary
            perf = analysis_results.get('performance', {})
            div = analysis_results.get('diversification', {})
            risk = analysis_results.get('risk', {})

            user_prompt = f"""
Portfolio: ${portfolio_summary.get('total_value', 0):,.2f} across {portfolio_summary.get('total_positions', 0)} positions
Return: {perf.get('total_return_percent', 0):+.2f}%
Volatility: {perf.get('volatility', 0):.2f}%
Sharpe Ratio: {perf.get('sharpe_ratio', 0):.2f}
Sector Count: {div.get('sector_count', 0)}
Portfolio Beta: {risk.get('portfolio_beta', 1.0):.2f}

Assess alignment with {user_strategy} strategy.
"""

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]

            response = self.llm.invoke(messages)
            return response.content.strip()

        except Exception as e:
            logger.error(f"Failed to generate strategy assessment: {e}")
            return f"Unable to generate strategy assessment at this time. Portfolio shows {portfolio_summary.get('total_positions', 0)} positions with {perf.get('total_return_percent', 0):+.2f}% return."
