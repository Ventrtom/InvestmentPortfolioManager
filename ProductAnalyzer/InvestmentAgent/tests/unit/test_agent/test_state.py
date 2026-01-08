"""
Unit tests for AgentState schema and state creation.
Tests state validation, initial state creation, and type checking.
"""

import pytest
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from src.agent.state import AgentState, create_initial_state


@pytest.mark.unit
class TestAgentState:
    """Test AgentState schema validation and creation."""

    # ========== create_initial_state tests ==========

    def test_create_initial_state_structure(self):
        """Test that create_initial_state returns correct structure."""
        state = create_initial_state()

        # Verify all required fields exist
        assert "messages" in state
        assert "user_intent" in state
        assert "pending_transaction" in state
        assert "portfolio_summary" in state
        assert "positions" in state
        assert "market_data" in state
        assert "performance_analysis" in state
        assert "diversification_analysis" in state
        assert "risk_analysis" in state
        assert "benchmarking_analysis" in state
        assert "recommendations" in state
        assert "report_sections" in state
        assert "chart_paths" in state
        assert "errors" in state
        assert "next_action" in state
        assert "query_results" in state
        assert "conversation_context" in state

    def test_create_initial_state_default_values(self):
        """Test that create_initial_state has correct default values."""
        state = create_initial_state()

        # Verify default values
        assert state["messages"] == []
        assert state["user_intent"] is None
        assert state["pending_transaction"] is None
        assert state["portfolio_summary"] is None
        assert state["positions"] is None
        assert state["market_data"] is None
        assert state["performance_analysis"] is None
        assert state["diversification_analysis"] is None
        assert state["risk_analysis"] is None
        assert state["benchmarking_analysis"] is None
        assert state["recommendations"] is None
        assert state["report_sections"] == []
        assert state["chart_paths"] == []
        assert state["errors"] == []
        assert state["next_action"] is None
        assert state["query_results"] is None
        assert state["conversation_context"] is None

    def test_create_initial_state_list_types(self):
        """Test that list fields are independent instances."""
        state1 = create_initial_state()
        state2 = create_initial_state()

        # Modify state1 lists
        state1["messages"].append(HumanMessage(content="test"))
        state1["report_sections"].append("section1")
        state1["chart_paths"].append("chart1.png")
        state1["errors"].append("error1")

        # Verify state2 is not affected
        assert len(state2["messages"]) == 0
        assert len(state2["report_sections"]) == 0
        assert len(state2["chart_paths"]) == 0
        assert len(state2["errors"]) == 0

    # ========== State modification tests ==========

    def test_state_message_assignment(self):
        """Test assigning messages to state."""
        state = create_initial_state()

        # Add messages
        messages = [
            HumanMessage(content="Hello"),
            AIMessage(content="Hi there!"),
            SystemMessage(content="System message")
        ]

        state["messages"] = messages

        assert len(state["messages"]) == 3
        assert isinstance(state["messages"][0], HumanMessage)
        assert isinstance(state["messages"][1], AIMessage)
        assert isinstance(state["messages"][2], SystemMessage)

    def test_state_intent_assignment(self):
        """Test assigning valid intents to state."""
        state = create_initial_state()

        valid_intents = [
            "generate_report",
            "log_transaction",
            "query_portfolio",
            "query_position",
            "market_data",
            "general_chat"
        ]

        for intent in valid_intents:
            state["user_intent"] = intent
            assert state["user_intent"] == intent

    def test_state_pending_transaction_assignment(self):
        """Test assigning pending transaction to state."""
        state = create_initial_state()

        pending_txn = {
            "ticker": "AAPL",
            "transaction_type": "BUY",
            "quantity": 10.0,
            "price": 150.00
        }

        state["pending_transaction"] = pending_txn

        assert state["pending_transaction"]["ticker"] == "AAPL"
        assert state["pending_transaction"]["quantity"] == 10.0

    def test_state_portfolio_summary_assignment(self):
        """Test assigning portfolio summary to state."""
        state = create_initial_state()

        portfolio_summary = {
            "total_value": 10000.00,
            "total_cost": 8000.00,
            "total_return": 2000.00,
            "total_return_percent": 25.0,
            "total_positions": 3,
            "positions": []
        }

        state["portfolio_summary"] = portfolio_summary

        assert state["portfolio_summary"]["total_value"] == 10000.00
        assert state["portfolio_summary"]["total_positions"] == 3

    def test_state_positions_assignment(self):
        """Test assigning positions list to state."""
        state = create_initial_state()

        positions = [
            {"ticker": "AAPL", "quantity": 10.0, "current_value_base_currency": 1750.00},
            {"ticker": "MSFT", "quantity": 5.0, "current_value_base_currency": 2100.00}
        ]

        state["positions"] = positions

        assert len(state["positions"]) == 2
        assert state["positions"][0]["ticker"] == "AAPL"

    def test_state_market_data_assignment(self):
        """Test assigning market data to state."""
        state = create_initial_state()

        market_data = {
            "AAPL": {
                "price": {"price": 175.50, "currency": "USD"},
                "fundamentals": {"pe_ratio": 28.5},
                "news": []
            }
        }

        state["market_data"] = market_data

        assert "AAPL" in state["market_data"]
        assert state["market_data"]["AAPL"]["price"]["price"] == 175.50

    def test_state_analysis_results_assignment(self):
        """Test assigning analysis results to state."""
        state = create_initial_state()

        # Performance analysis
        state["performance_analysis"] = {
            "total_return": 25.0,
            "sharpe_ratio": 1.5
        }

        # Diversification analysis
        state["diversification_analysis"] = {
            "sector": {"Technology": 60.0, "Financials": 40.0},
            "overall_diversity_score": 75.0
        }

        # Risk analysis
        state["risk_analysis"] = {
            "var_95": -0.05,
            "beta": 1.2
        }

        assert state["performance_analysis"]["total_return"] == 25.0
        assert state["diversification_analysis"]["overall_diversity_score"] == 75.0
        assert state["risk_analysis"]["beta"] == 1.2

    def test_state_recommendations_assignment(self):
        """Test assigning recommendations to state."""
        state = create_initial_state()

        recommendations = [
            {
                "ticker": "AAPL",
                "action": "HOLD",
                "reasoning": "Strong fundamentals",
                "confidence": 0.85
            },
            {
                "ticker": "GOOGL",
                "action": "BUY",
                "reasoning": "Undervalued",
                "confidence": 0.75
            }
        ]

        state["recommendations"] = recommendations

        assert len(state["recommendations"]) == 2
        assert state["recommendations"][0]["action"] == "HOLD"

    def test_state_report_sections_assignment(self):
        """Test assigning report sections to state."""
        state = create_initial_state()

        sections = [
            "# Portfolio Report\n\nExecutive summary...",
            "## Performance Analysis\n\nTotal return: 25%...",
            "## Recommendations\n\n1. Hold AAPL..."
        ]

        state["report_sections"] = sections

        assert len(state["report_sections"]) == 3
        assert "Portfolio Report" in state["report_sections"][0]

    def test_state_chart_paths_assignment(self):
        """Test assigning chart paths to state."""
        state = create_initial_state()

        chart_paths = [
            "data/charts/performance_20241215.png",
            "data/charts/sectors_20241215.png",
            "data/charts/risk_20241215.png"
        ]

        state["chart_paths"] = chart_paths

        assert len(state["chart_paths"]) == 3
        assert "performance" in state["chart_paths"][0]

    def test_state_errors_assignment(self):
        """Test assigning errors to state."""
        state = create_initial_state()

        errors = [
            "Portfolio fetch error: Database connection failed",
            "Market data error: API timeout",
            "Analysis error: Insufficient data"
        ]

        state["errors"] = errors

        assert len(state["errors"]) == 3
        assert "Database connection failed" in state["errors"][0]

    def test_state_next_action_assignment(self):
        """Test assigning next_action to state."""
        state = create_initial_state()

        valid_next_actions = ["report", "transaction", "query", "chat", "end"]

        for action in valid_next_actions:
            state["next_action"] = action
            assert state["next_action"] == action

    def test_state_query_results_assignment(self):
        """Test assigning query results to state."""
        state = create_initial_state()

        query_results = {
            "matched_transactions": [
                {"ticker": "AAPL", "date": "2024-01-15", "type": "BUY"}
            ],
            "total_matches": 1
        }

        state["query_results"] = query_results

        assert state["query_results"]["total_matches"] == 1

    def test_state_conversation_context_assignment(self):
        """Test assigning conversation context to state."""
        state = create_initial_state()

        context = "User previously asked about AAPL performance. Current topic: portfolio diversification."

        state["conversation_context"] = context

        assert "AAPL" in state["conversation_context"]
        assert "diversification" in state["conversation_context"]

    # ========== State update tests ==========

    def test_state_incremental_error_appending(self):
        """Test appending errors incrementally."""
        state = create_initial_state()

        # Append errors one by one
        state["errors"].append("Error 1")
        assert len(state["errors"]) == 1

        state["errors"].append("Error 2")
        assert len(state["errors"]) == 2

        state["errors"].append("Error 3")
        assert len(state["errors"]) == 3

    def test_state_message_accumulation(self):
        """Test accumulating messages over conversation."""
        state = create_initial_state()

        # Simulate conversation
        state["messages"].append(HumanMessage(content="What's my portfolio value?"))
        assert len(state["messages"]) == 1

        state["messages"].append(AIMessage(content="Your portfolio is worth $10,000"))
        assert len(state["messages"]) == 2

        state["messages"].append(HumanMessage(content="What about AAPL?"))
        assert len(state["messages"]) == 3

        state["messages"].append(AIMessage(content="AAPL is up 15%"))
        assert len(state["messages"]) == 4

    def test_state_report_sections_accumulation(self):
        """Test building report sections incrementally."""
        state = create_initial_state()

        # Add sections one by one
        state["report_sections"].append("# Executive Summary")
        state["report_sections"].append("## Performance")
        state["report_sections"].append("## Diversification")
        state["report_sections"].append("## Risk Analysis")

        assert len(state["report_sections"]) == 4

    def test_state_partial_update(self):
        """Test updating only specific fields."""
        state = create_initial_state()

        # Update only intent
        state["user_intent"] = "query_portfolio"
        assert state["user_intent"] == "query_portfolio"
        assert state["next_action"] is None  # Other fields unchanged

        # Update only next_action
        state["next_action"] = "end"
        assert state["next_action"] == "end"
        assert len(state["errors"]) == 0  # Other fields unchanged

    # ========== Edge cases ==========

    def test_state_empty_lists_behavior(self):
        """Test behavior with empty lists."""
        state = create_initial_state()

        # Empty lists should be falsy
        assert not state["messages"]
        assert not state["report_sections"]
        assert not state["chart_paths"]
        assert not state["errors"]

        # But should still be lists
        assert isinstance(state["messages"], list)
        assert isinstance(state["report_sections"], list)
        assert isinstance(state["chart_paths"], list)
        assert isinstance(state["errors"], list)

    def test_state_none_values_behavior(self):
        """Test behavior with None values."""
        state = create_initial_state()

        # None values should be falsy
        assert not state["user_intent"]
        assert not state["pending_transaction"]
        assert not state["portfolio_summary"]
        assert not state["positions"]

        # But should be None, not empty list
        assert state["user_intent"] is None
        assert state["pending_transaction"] is None

    def test_state_complex_nested_structure(self):
        """Test state with complex nested data structures."""
        state = create_initial_state()

        # Complex portfolio summary with nested structures
        state["portfolio_summary"] = {
            "total_value": 50000.00,
            "positions": [
                {
                    "ticker": "AAPL",
                    "quantity": 10.0,
                    "metadata": {
                        "sector": "Technology",
                        "industry": "Consumer Electronics",
                        "exchange": "NASDAQ"
                    },
                    "performance": {
                        "return_percent": 25.0,
                        "unrealized_gain": 500.00
                    }
                }
            ]
        }

        # Verify nested access works
        assert state["portfolio_summary"]["positions"][0]["ticker"] == "AAPL"
        assert state["portfolio_summary"]["positions"][0]["metadata"]["sector"] == "Technology"
        assert state["portfolio_summary"]["positions"][0]["performance"]["return_percent"] == 25.0
