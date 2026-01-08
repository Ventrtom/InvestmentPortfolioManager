"""
Unit tests for LangGraph edge functions (routing logic).
Tests conditional routing based on state to determine next node execution.
"""

import pytest

from src.agent.edges import (
    route_by_intent,
    route_after_portfolio_fetch,
    route_after_analysis,
    should_continue_transaction,
    route_by_next_action
)
from src.agent.state import create_initial_state


@pytest.mark.unit
class TestRouteByIntent:
    """Test intent-based routing logic."""

    def test_route_query_portfolio(self):
        """Test routing for query_portfolio intent."""
        state = create_initial_state()
        state["user_intent"] = "query_portfolio"

        result = route_by_intent(state)

        assert result == "query_portfolio"

    def test_route_query_position(self):
        """Test routing for query_position intent (maps to query_portfolio)."""
        state = create_initial_state()
        state["user_intent"] = "query_position"

        result = route_by_intent(state)

        # query_position should route to query_portfolio node
        assert result == "query_portfolio"

    def test_route_market_data(self):
        """Test routing for market_data intent."""
        state = create_initial_state()
        state["user_intent"] = "market_data"

        result = route_by_intent(state)

        assert result == "market_data"

    def test_route_log_transaction(self):
        """Test routing for log_transaction intent."""
        state = create_initial_state()
        state["user_intent"] = "log_transaction"

        result = route_by_intent(state)

        assert result == "log_transaction"

    def test_route_generate_report(self):
        """Test routing for generate_report intent."""
        state = create_initial_state()
        state["user_intent"] = "generate_report"

        result = route_by_intent(state)

        assert result == "generate_report"

    def test_route_general_chat(self):
        """Test routing for general_chat intent."""
        state = create_initial_state()
        state["user_intent"] = "general_chat"

        result = route_by_intent(state)

        assert result == "general_chat"

    def test_route_invalid_intent_defaults_to_chat(self):
        """Test that invalid intent defaults to general_chat."""
        state = create_initial_state()
        state["user_intent"] = "invalid_intent"

        result = route_by_intent(state)

        assert result == "general_chat"

    def test_route_no_intent_defaults_to_chat(self):
        """Test that missing intent defaults to general_chat."""
        state = create_initial_state()
        # No user_intent set (None)

        result = route_by_intent(state)

        assert result == "general_chat"


@pytest.mark.unit
class TestRouteAfterPortfolioFetch:
    """Test routing after portfolio fetch."""

    def test_route_with_positions_continues_to_market_data(self):
        """Test routing continues to market_data when portfolio has positions."""
        state = create_initial_state()
        state["portfolio_summary"] = {
            "total_value": 15000.00,
            "total_positions": 3,
            "positions": [
                {"ticker": "AAPL"},
                {"ticker": "MSFT"},
                {"ticker": "VTI"}
            ]
        }

        result = route_after_portfolio_fetch(state)

        assert result == "market_data"

    def test_route_with_empty_portfolio_ends(self):
        """Test routing ends when portfolio is empty."""
        state = create_initial_state()
        state["portfolio_summary"] = {
            "total_value": 0.0,
            "total_positions": 0,
            "positions": []
        }

        result = route_after_portfolio_fetch(state)

        assert result == "end"

    def test_route_with_zero_positions_ends(self):
        """Test routing ends when total_positions is 0."""
        state = create_initial_state()
        state["portfolio_summary"] = {
            "total_positions": 0
        }

        result = route_after_portfolio_fetch(state)

        assert result == "end"

    def test_route_with_no_portfolio_summary_ends(self):
        """Test routing ends when portfolio_summary is None."""
        state = create_initial_state()
        state["portfolio_summary"] = None

        result = route_after_portfolio_fetch(state)

        assert result == "end"

    def test_route_with_single_position_continues(self):
        """Test routing continues even with single position."""
        state = create_initial_state()
        state["portfolio_summary"] = {
            "total_positions": 1,
            "positions": [{"ticker": "AAPL"}]
        }

        result = route_after_portfolio_fetch(state)

        assert result == "market_data"


@pytest.mark.unit
class TestRouteAfterAnalysis:
    """Test routing after analysis completion."""

    def test_route_after_analysis_always_ends(self):
        """Test that route_after_analysis always ends."""
        state = create_initial_state()

        result = route_after_analysis(state)

        assert result == "end"

    def test_route_after_analysis_with_results(self):
        """Test routing after analysis with results in state."""
        state = create_initial_state()
        state["performance_analysis"] = {"total_return": 25.0}
        state["diversification_analysis"] = {"diversity_score": 75.0}
        state["risk_analysis"] = {"var_95": -0.05}

        result = route_after_analysis(state)

        # Still ends regardless of analysis results
        assert result == "end"


@pytest.mark.unit
class TestShouldContinueTransaction:
    """Test transaction continuation logic."""

    def test_continue_transaction_when_incomplete(self):
        """Test continuation when transaction is incomplete."""
        state = create_initial_state()
        state["pending_transaction"] = {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 10.0
            # Missing: price, transaction_date
        }

        result = should_continue_transaction(state)

        assert result == "continue"

    def test_end_transaction_when_complete(self):
        """Test ending when transaction has all required fields."""
        state = create_initial_state()
        state["pending_transaction"] = {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 10.0,
            "price": 150.00,
            "transaction_date": "2024-12-15"
        }

        result = should_continue_transaction(state)

        assert result == "end"

    def test_continue_when_no_pending_transaction(self):
        """Test continuation when no pending transaction exists."""
        state = create_initial_state()
        state["pending_transaction"] = None

        result = should_continue_transaction(state)

        assert result == "continue"

    def test_continue_when_empty_pending_transaction(self):
        """Test continuation when pending transaction is empty dict."""
        state = create_initial_state()
        state["pending_transaction"] = {}

        result = should_continue_transaction(state)

        assert result == "continue"

    def test_continue_when_only_ticker(self):
        """Test continuation with only ticker field."""
        state = create_initial_state()
        state["pending_transaction"] = {"ticker": "AAPL"}

        result = should_continue_transaction(state)

        assert result == "continue"

    def test_continue_when_only_type_and_quantity(self):
        """Test continuation with partial fields."""
        state = create_initial_state()
        state["pending_transaction"] = {
            "transaction_type": "BUY",
            "quantity": 10.0
        }

        result = should_continue_transaction(state)

        assert result == "continue"

    def test_end_with_all_required_plus_optional(self):
        """Test ending when has all required plus optional fields."""
        state = create_initial_state()
        state["pending_transaction"] = {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 10.0,
            "price": 150.00,
            "transaction_date": "2024-12-15",
            "currency": "USD",  # Optional
            "fees": 5.00,  # Optional
            "notes": "Initial purchase"  # Optional
        }

        result = should_continue_transaction(state)

        assert result == "end"


@pytest.mark.unit
class TestRouteByNextAction:
    """Test generic routing by next_action field."""

    def test_route_to_end(self):
        """Test routing to end."""
        state = create_initial_state()
        state["next_action"] = "end"

        result = route_by_next_action(state)

        assert result == "end"

    def test_route_to_query_portfolio(self):
        """Test routing to query_portfolio."""
        state = create_initial_state()
        state["next_action"] = "query_portfolio"

        result = route_by_next_action(state)

        assert result == "query_portfolio"

    def test_route_to_general_chat(self):
        """Test routing to general_chat."""
        state = create_initial_state()
        state["next_action"] = "general_chat"

        result = route_by_next_action(state)

        assert result == "general_chat"

    def test_route_with_no_next_action_defaults_to_end(self):
        """Test that missing next_action defaults to end."""
        state = create_initial_state()
        # No next_action set (None)

        result = route_by_next_action(state)

        assert result == "end"

    def test_route_with_invalid_action_defaults_to_end(self):
        """Test that invalid next_action defaults to end."""
        state = create_initial_state()
        state["next_action"] = "invalid_action"

        result = route_by_next_action(state)

        assert result == "end"

    def test_route_with_empty_string_defaults_to_end(self):
        """Test that empty string next_action defaults to end."""
        state = create_initial_state()
        state["next_action"] = ""

        result = route_by_next_action(state)

        assert result == "end"


@pytest.mark.unit
class TestEdgeCombinations:
    """Test edge routing in workflow scenarios."""

    def test_workflow_generate_report_routing(self):
        """Test typical generate_report workflow routing."""
        # Step 1: Intent classification
        state = create_initial_state()
        state["user_intent"] = "generate_report"

        route1 = route_by_intent(state)
        assert route1 == "generate_report"

        # Step 2: After portfolio fetch (has positions)
        state["portfolio_summary"] = {"total_positions": 3}

        route2 = route_after_portfolio_fetch(state)
        assert route2 == "market_data"

        # Step 3: After analysis
        route3 = route_after_analysis(state)
        assert route3 == "end"

    def test_workflow_query_portfolio_routing(self):
        """Test typical query_portfolio workflow routing."""
        # Intent classification
        state = create_initial_state()
        state["user_intent"] = "query_portfolio"

        route = route_by_intent(state)
        assert route == "query_portfolio"

        # Query handler sets next_action to end
        state["next_action"] = "end"

        final_route = route_by_next_action(state)
        assert final_route == "end"

    def test_workflow_empty_portfolio_routing(self):
        """Test workflow with empty portfolio ends early."""
        state = create_initial_state()
        state["user_intent"] = "generate_report"
        state["portfolio_summary"] = {"total_positions": 0}

        # Should route to generate_report initially
        route1 = route_by_intent(state)
        assert route1 == "generate_report"

        # But after portfolio fetch, should end (no positions)
        route2 = route_after_portfolio_fetch(state)
        assert route2 == "end"

    def test_workflow_transaction_logging_multi_turn(self):
        """Test multi-turn transaction logging routing."""
        state = create_initial_state()
        state["user_intent"] = "log_transaction"

        # Start transaction
        route1 = route_by_intent(state)
        assert route1 == "log_transaction"

        # Incomplete transaction - continue
        state["pending_transaction"] = {"ticker": "AAPL"}
        route2 = should_continue_transaction(state)
        assert route2 == "continue"

        # Still incomplete
        state["pending_transaction"]["quantity"] = 10.0
        route3 = should_continue_transaction(state)
        assert route3 == "continue"

        # Complete transaction - end
        state["pending_transaction"].update({
            "transaction_type": "BUY",
            "price": 150.00,
            "transaction_date": "2024-12-15"
        })
        route4 = should_continue_transaction(state)
        assert route4 == "end"
