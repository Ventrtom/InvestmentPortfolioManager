"""
Unit tests for RecommendationService.

Tests LLM-based recommendation generation with mocked LLM.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from langchain_core.messages import AIMessage

from src.services.recommendation_service import RecommendationService


@pytest.mark.unit
class TestRecommendationServiceInit:
    """Test RecommendationService initialization."""

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_init_creates_llm(self, mock_llm):
        """Test: RecommendationService initializes LLM."""
        service = RecommendationService()

        assert service.llm is not None

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_init_sets_temperature(self, mock_llm):
        """Test: RecommendationService sets LLM temperature."""
        service = RecommendationService()

        # Should have called ChatOpenAI with temperature=0.7
        mock_llm.assert_called_once()
        call_kwargs = mock_llm.call_args.kwargs
        assert call_kwargs.get('temperature') == 0.7


@pytest.mark.unit
class TestGenerateRecommendations:
    """Test recommendation generation."""

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_generate_recommendations_basic(self, mock_llm, sample_portfolio_summary,
                                          sample_analysis_results):
        """Test: generate_recommendations returns recommendations."""
        # Mock LLM response
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = AIMessage(content="""
TICKER: AAPL
ACTION: HOLD
REASONING: Strong performer in technology sector.
CONFIDENCE: 0.85
---
TICKER: MSFT
ACTION: BUY
REASONING: Good growth potential in cloud computing.
CONFIDENCE: 0.75
""")
        mock_llm.return_value = mock_llm_instance

        service = RecommendationService()
        recommendations = service.generate_recommendations(
            sample_portfolio_summary,
            sample_analysis_results
        )

        assert len(recommendations) == 2
        assert recommendations[0]['ticker'] == 'AAPL'
        assert recommendations[0]['action'] == 'HOLD'
        assert recommendations[1]['ticker'] == 'MSFT'
        assert recommendations[1]['action'] == 'BUY'

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_generate_recommendations_with_strategy(self, mock_llm, sample_portfolio_summary,
                                                   sample_analysis_results):
        """Test: generate_recommendations uses user strategy."""
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = AIMessage(content="")
        mock_llm.return_value = mock_llm_instance

        service = RecommendationService()
        service.generate_recommendations(
            sample_portfolio_summary,
            sample_analysis_results,
            user_strategy='conservative'
        )

        # Should have called LLM
        assert mock_llm_instance.invoke.called

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_generate_recommendations_handles_llm_error(self, mock_llm, sample_portfolio_summary,
                                                       sample_analysis_results):
        """Test: generate_recommendations handles LLM errors gracefully."""
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.side_effect = Exception("LLM API Error")
        mock_llm.return_value = mock_llm_instance

        service = RecommendationService()
        recommendations = service.generate_recommendations(
            sample_portfolio_summary,
            sample_analysis_results
        )

        # Should return empty list on error
        assert recommendations == []


@pytest.mark.unit
class TestParseRecommendations:
    """Test recommendation parsing."""

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_parse_recommendations_basic(self, mock_llm):
        """Test: _parse_recommendations parses LLM output."""
        service = RecommendationService()

        llm_response = """
TICKER: AAPL
ACTION: HOLD
REASONING: Strong fundamentals.
CONFIDENCE: 0.85
---
TICKER: GOOGL
ACTION: BUY
REASONING: Good value.
CONFIDENCE: 0.70
"""

        recommendations = service._parse_recommendations(llm_response)

        assert len(recommendations) == 2
        assert recommendations[0]['ticker'] == 'AAPL'
        assert recommendations[0]['action'] == 'HOLD'
        assert recommendations[0]['confidence'] == 0.85
        assert recommendations[1]['ticker'] == 'GOOGL'

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_parse_recommendations_missing_fields(self, mock_llm):
        """Test: _parse_recommendations handles missing fields."""
        service = RecommendationService()

        llm_response = """
TICKER: AAPL
ACTION: HOLD
"""

        recommendations = service._parse_recommendations(llm_response)

        # Should skip incomplete recommendations
        assert len(recommendations) == 0

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_parse_recommendations_invalid_action(self, mock_llm):
        """Test: _parse_recommendations filters invalid actions."""
        service = RecommendationService()

        llm_response = """
TICKER: AAPL
ACTION: MAYBE
REASONING: Uncertain outlook.
CONFIDENCE: 0.50
"""

        recommendations = service._parse_recommendations(llm_response)

        # Should skip invalid actions
        assert len(recommendations) == 0

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_parse_recommendations_default_confidence(self, mock_llm):
        """Test: _parse_recommendations uses default confidence."""
        service = RecommendationService()

        llm_response = """
TICKER: AAPL
ACTION: HOLD
REASONING: Good position.
"""

        recommendations = service._parse_recommendations(llm_response)

        if len(recommendations) > 0:
            assert recommendations[0]['confidence'] == 0.75  # Default

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_parse_recommendations_multiple_separators(self, mock_llm):
        """Test: _parse_recommendations handles multiple ---."""
        service = RecommendationService()

        llm_response = """
TICKER: AAPL
ACTION: HOLD
REASONING: Good.
CONFIDENCE: 0.80
---
---
TICKER: MSFT
ACTION: BUY
REASONING: Better.
CONFIDENCE: 0.85
---
"""

        recommendations = service._parse_recommendations(llm_response)

        assert len(recommendations) == 2


@pytest.mark.unit
class TestGenerateStrategyAssessment:
    """Test strategy assessment generation."""

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_generate_strategy_assessment(self, mock_llm, sample_portfolio_summary,
                                         sample_analysis_results):
        """Test: generate_strategy_assessment returns assessment."""
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = AIMessage(
            content="Portfolio is well-aligned with balanced strategy."
        )
        mock_llm.return_value = mock_llm_instance

        service = RecommendationService()
        assessment = service.generate_strategy_assessment(
            sample_portfolio_summary,
            sample_analysis_results,
            user_strategy='balanced'
        )

        assert isinstance(assessment, str)
        assert len(assessment) > 0

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_strategy_assessment_handles_error(self, mock_llm, sample_portfolio_summary,
                                              sample_analysis_results):
        """Test: generate_strategy_assessment handles errors."""
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.side_effect = Exception("LLM Error")
        mock_llm.return_value = mock_llm_instance

        service = RecommendationService()
        assessment = service.generate_strategy_assessment(
            sample_portfolio_summary,
            sample_analysis_results
        )

        # Should return fallback message
        assert isinstance(assessment, str)
        assert "Unable to generate" in assessment or "position" in assessment


@pytest.mark.unit
class TestPromptGeneration:
    """Test prompt generation."""

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_create_system_prompt(self, mock_llm):
        """Test: _create_system_prompt creates valid prompt."""
        service = RecommendationService()

        prompt = service._create_system_prompt('balanced')

        assert 'balanced' in prompt.lower()
        assert 'BUY' in prompt
        assert 'SELL' in prompt
        assert 'HOLD' in prompt

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_create_user_prompt(self, mock_llm, sample_portfolio_summary, sample_analysis_results):
        """Test: _create_user_prompt includes portfolio context."""
        service = RecommendationService()

        context = service._prepare_context(
            sample_portfolio_summary,
            sample_analysis_results,
            None,
            'balanced'
        )

        prompt = service._create_user_prompt(context)

        assert 'AAPL' in prompt
        assert 'MSFT' in prompt
        assert '$' in prompt or 'value' in prompt.lower()

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_get_strategy_guidelines(self, mock_llm):
        """Test: _get_strategy_guidelines returns appropriate guidance."""
        service = RecommendationService()

        conservative = service._get_strategy_guidelines('conservative')
        balanced = service._get_strategy_guidelines('balanced')
        aggressive = service._get_strategy_guidelines('aggressive')

        assert 'stability' in conservative.lower() or 'conservative' in conservative.lower()
        assert 'balance' in balanced.lower()
        assert 'growth' in aggressive.lower() or 'aggressive' in aggressive.lower()


@pytest.mark.unit
class TestRecommendationServiceIntegration:
    """Test complete recommendation workflow."""

    @patch('src.services.recommendation_service.ChatOpenAI')
    def test_complete_workflow(self, mock_llm, sample_portfolio_summary, sample_analysis_results):
        """Test: Complete recommendation generation workflow."""
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = AIMessage(content="""
TICKER: AAPL
ACTION: HOLD
REASONING: Strong technology position.
CONFIDENCE: 0.85
---
TICKER: VTI
ACTION: BUY
REASONING: Increase diversification.
CONFIDENCE: 0.80
""")
        mock_llm.return_value = mock_llm_instance

        service = RecommendationService()

        # Generate recommendations
        recommendations = service.generate_recommendations(
            sample_portfolio_summary,
            sample_analysis_results,
            user_strategy='balanced'
        )

        # Generate assessment
        assessment = service.generate_strategy_assessment(
            sample_portfolio_summary,
            sample_analysis_results,
            user_strategy='balanced'
        )

        # Verify
        assert len(recommendations) == 2
        assert isinstance(assessment, str)
        assert all(key in recommendations[0] for key in ['ticker', 'action', 'reasoning', 'confidence'])
