"""
Agent Graph - LangGraph workflow definition and compilation.
This file defines the complete agent workflow as a state graph.
"""

from typing import Optional
import sqlite3
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from loguru import logger

from .state import AgentState
from .nodes import (
    intent_classifier_node,
    portfolio_fetch_node,
    market_data_node,
    performance_analysis_node,
    diversification_analysis_node,
    risk_analysis_node,
    recommendation_engine_node,
    visualization_node,
    report_assembly_node,
    query_handler_node,
    conversation_node,
    transaction_logger_node
)
from .edges import (
    route_by_intent,
    route_after_portfolio_fetch,
    route_after_analysis
)
from config.settings import settings


def create_agent_graph(checkpointer: Optional[MemorySaver] = None):
    """
    Create and compile the investment agent LangGraph workflow.

    Args:
        checkpointer: Optional MemorySaver for conversation memory persistence

    Returns:
        Compiled StateGraph ready for invocation
    """
    logger.info("Creating agent graph...")

    # Initialize StateGraph with AgentState schema
    workflow = StateGraph(AgentState)

    # ========================================================================
    # Add Nodes
    # ========================================================================

    # Entry point - classifies user intent
    workflow.add_node("intent_classifier", intent_classifier_node)

    # Portfolio data nodes
    workflow.add_node("portfolio_fetch", portfolio_fetch_node)
    workflow.add_node("fetch_market_data", market_data_node)

    # Analysis nodes (can run in parallel)
    workflow.add_node("run_performance_analysis", performance_analysis_node)
    workflow.add_node("run_diversification_analysis", diversification_analysis_node)
    workflow.add_node("run_risk_analysis", risk_analysis_node)

    # Report generation nodes
    workflow.add_node("generate_recommendations", recommendation_engine_node)
    workflow.add_node("generate_charts", visualization_node)
    workflow.add_node("assemble_report", report_assembly_node)

    # Action nodes
    workflow.add_node("query_portfolio", query_handler_node)
    workflow.add_node("log_transaction", transaction_logger_node)
    workflow.add_node("general_chat", conversation_node)

    # ========================================================================
    # Define Entry Point
    # ========================================================================

    workflow.set_entry_point("intent_classifier")

    # ========================================================================
    # Add Conditional Edges
    # ========================================================================

    # From intent_classifier, route based on user intent
    workflow.add_conditional_edges(
        "intent_classifier",
        route_by_intent,
        {
            "query_portfolio": "query_portfolio",
            "query_position": "query_portfolio",
            "market_data": "portfolio_fetch",  # Need portfolio data first
            "log_transaction": "log_transaction",
            "generate_report": "portfolio_fetch",  # Start report generation
            "general_chat": "general_chat"
        }
    )

    # From portfolio_fetch, continue to fetch_market_data or end
    workflow.add_conditional_edges(
        "portfolio_fetch",
        route_after_portfolio_fetch,
        {
            "market_data": "fetch_market_data",
            "end": END
        }
    )

    # From fetch_market_data, run analysis nodes
    # For now, we'll route directly to run_performance_analysis
    # In a full implementation, these could run in parallel
    workflow.add_edge("fetch_market_data", "run_performance_analysis")
    workflow.add_edge("run_performance_analysis", "run_diversification_analysis")
    workflow.add_edge("run_diversification_analysis", "run_risk_analysis")

    # From run_risk_analysis, generate recommendations
    workflow.add_edge("run_risk_analysis", "generate_recommendations")

    # From generate_recommendations, create visualizations
    workflow.add_edge("generate_recommendations", "generate_charts")

    # From generate_charts, assemble the final report
    workflow.add_edge("generate_charts", "assemble_report")

    # From assemble_report, end the workflow
    workflow.add_edge("assemble_report", END)

    # From query_portfolio, end
    workflow.add_edge("query_portfolio", END)

    # From log_transaction, end
    # In a full implementation, this would have conditional logic for multi-turn
    workflow.add_edge("log_transaction", END)

    # From general_chat, end
    workflow.add_edge("general_chat", END)

    # ========================================================================
    # Compile Graph
    # ========================================================================

    if checkpointer:
        logger.info("Compiling graph with memory persistence (SqliteSaver)")
        compiled_graph = workflow.compile(checkpointer=checkpointer)
    else:
        logger.info("Compiling graph without memory persistence")
        compiled_graph = workflow.compile()

    logger.success("Agent graph compiled successfully")

    return compiled_graph


def create_agent_with_memory():
    """
    Create agent graph with persistent conversation memory using CustomSqliteSaver.

    Returns:
        Compiled graph with memory persistence
    """
    logger.info("Initializing agent with CustomSqliteSaver for persistent memory...")

    # Import settings and custom checkpointer here to avoid circular imports
    from config.settings import settings
    from src.memory.custom_checkpointer import CustomSqliteSaver

    # Get checkpoint database path
    checkpoint_db_path = settings.DATABASE_PATH.replace("portfolio.db", "agent_checkpoints.db")

    # Create SQLite connection with required settings
    conn = sqlite3.connect(
        checkpoint_db_path,
        check_same_thread=False,  # Required for SqliteSaver threading
        timeout=10.0
    )

    # Enable WAL mode for better concurrency
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")

    # Create checkpointer with CustomSqliteSaver (handles message metadata serialization)
    checkpointer = CustomSqliteSaver(conn)

    logger.info(f"CustomSqliteSaver configured at: {checkpoint_db_path}")
    logger.info("Conversation state will persist across process restarts")

    # Create and return compiled graph with checkpointer
    return create_agent_graph(checkpointer=checkpointer)


def create_agent_stateless():
    """
    Create agent graph without memory persistence (stateless).
    Useful for testing or single-shot interactions.

    Returns:
        Compiled graph without memory
    """
    logger.info("Initializing stateless agent...")
    return create_agent_graph(checkpointer=None)


# Default: export agent with memory
def get_agent():
    """
    Get the default agent instance with memory persistence.

    Returns:
        Compiled agent graph ready for use
    """
    return create_agent_with_memory()


__all__ = [
    'create_agent_graph',
    'create_agent_with_memory',
    'create_agent_stateless',
    'get_agent'
]
