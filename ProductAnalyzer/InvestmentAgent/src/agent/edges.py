"""
Agent Edges - Conditional routing logic for LangGraph workflow.
Edge functions determine which node to execute next based on state.
"""

from typing import Literal
from loguru import logger

from .state import AgentState


def route_by_intent(
    state: AgentState
) -> Literal["query_portfolio", "query_position", "market_data", "log_transaction", "generate_report", "general_chat"]:
    """
    Route to appropriate node based on classified user intent.

    This is the main routing function after intent classification.
    """
    intent = state.get("user_intent", "general_chat")

    logger.info(f"Routing by intent: {intent}")

    # Map intents to node names
    intent_mapping = {
        "query_portfolio": "query_portfolio",
        "query_position": "query_portfolio",  # Both use query_handler_node
        "market_data": "market_data",
        "log_transaction": "log_transaction",
        "generate_report": "generate_report",
        "general_chat": "general_chat"
    }

    route = intent_mapping.get(intent, "general_chat")
    logger.debug(f"Routed to: {route}")

    return route


def route_after_portfolio_fetch(
    state: AgentState
) -> Literal["market_data", "end"]:
    """
    Route after portfolio fetch.
    Continue to market data fetch or end if portfolio is empty.
    """
    portfolio_summary = state.get("portfolio_summary")

    if not portfolio_summary or portfolio_summary.get('total_positions', 0) == 0:
        logger.warning("Empty portfolio, skipping market data fetch")
        return "end"

    logger.info("Portfolio fetched, continuing to market data")
    return "market_data"


def route_after_analysis(
    state: AgentState
) -> Literal["end"]:
    """
    Route after all analysis nodes complete.
    Currently always ends, but could route to report generation or recommendations.
    """
    logger.info("Analysis complete, ending workflow")
    return "end"


def should_continue_transaction(
    state: AgentState
) -> Literal["log_transaction", "end"]:
    """
    Determine if transaction logging conversation should continue.

    If there's a pending transaction that needs more info, route back to log_transaction.
    Otherwise, end the workflow and wait for user's next message.

    Note: Multi-turn is handled by the user sending new messages, which restarts
    the graph with persisted state (via MemorySaver checkpointing).
    """
    pending_transaction = state.get("pending_transaction")

    # If transaction was just saved (pending cleared), end
    if not pending_transaction:
        logger.info("No pending transaction, ending workflow")
        return "end"

    # If transaction is incomplete, check is_complete flag
    is_complete = pending_transaction.get("is_complete", False)

    if is_complete and not state.get("transaction_confirmed", False):
        logger.info("Transaction complete but not confirmed yet, ending to wait for user confirmation")
        return "end"

    logger.info("Transaction flow complete, ending workflow")
    return "end"


def route_by_next_action(
    state: AgentState
) -> Literal["end", "query_portfolio", "general_chat"]:
    """
    Generic routing based on next_action field in state.
    Used as a fallback or for explicit routing.
    """
    next_action = state.get("next_action", "end")

    logger.info(f"Routing by next_action: {next_action}")

    valid_actions = ["end", "query_portfolio", "general_chat"]

    if next_action in valid_actions:
        return next_action
    else:
        logger.warning(f"Invalid next_action '{next_action}', defaulting to end")
        return "end"


# Export all edge functions
__all__ = [
    'route_by_intent',
    'route_after_portfolio_fetch',
    'route_after_analysis',
    'should_continue_transaction',
    'route_by_next_action'
]
