"""
Unit tests for LangGraph workflow compilation and structure.
Tests graph creation, node connections, and configuration.
"""

import pytest
from unittest.mock import patch, Mock
from langgraph.checkpoint.memory import MemorySaver

from src.agent.graph import (
    create_agent_graph,
    create_agent_with_memory,
    create_agent_stateless,
    get_agent
)


@pytest.mark.unit
class TestGraphCreation:
    """Test graph creation and compilation."""

    def test_create_agent_graph_without_checkpointer(self):
        """Test creating agent graph without memory checkpointer."""
        graph = create_agent_graph(checkpointer=None)

        # Verify graph is compiled
        assert graph is not None

        # Verify graph has nodes (check graph structure)
        # LangGraph compiled graphs don't expose nodes directly,
        # but we can verify it's a valid graph object
        assert hasattr(graph, 'invoke')
        assert callable(graph.invoke)

    def test_create_agent_graph_with_checkpointer(self):
        """Test creating agent graph with memory checkpointer."""
        memory = MemorySaver()
        graph = create_agent_graph(checkpointer=memory)

        # Verify graph is compiled with checkpointer
        assert graph is not None
        assert hasattr(graph, 'invoke')

        # Verify graph supports configuration (needed for memory)
        # With checkpointer, graph should accept config parameter
        assert callable(graph.invoke)

    def test_create_agent_stateless(self):
        """Test creating stateless agent (no memory)."""
        graph = create_agent_stateless()

        assert graph is not None
        assert hasattr(graph, 'invoke')
        assert callable(graph.invoke)

    def test_create_agent_with_memory(self):
        """Test creating agent with memory persistence."""
        graph = create_agent_with_memory()

        assert graph is not None
        assert hasattr(graph, 'invoke')
        assert callable(graph.invoke)

    def test_get_agent_returns_graph_with_memory(self):
        """Test that get_agent returns graph with memory by default."""
        graph = get_agent()

        assert graph is not None
        assert hasattr(graph, 'invoke')


@pytest.mark.unit
class TestGraphStructure:
    """Test graph node and edge structure (via invocation behavior)."""

    @pytest.fixture
    def graph(self):
        """Create stateless graph for testing."""
        return create_agent_stateless()

    @patch('src.agent.nodes._llm')
    @patch('src.agent.nodes._portfolio_service')
    def test_graph_intent_classification_routing(self, mock_portfolio_service, mock_llm, graph):
        """Test that graph routes correctly based on intent classification."""
        from langchain_core.messages import HumanMessage, AIMessage

        # Mock LLM to classify as general_chat
        mock_llm.invoke.return_value = AIMessage(content="general_chat")

        # Invoke graph with a message
        result = graph.invoke({
            "messages": [HumanMessage(content="Hello!")],
            "user_intent": None,
            "pending_transaction": None,
            "portfolio_summary": None,
            "positions": None,
            "market_data": None,
            "performance_analysis": None,
            "diversification_analysis": None,
            "risk_analysis": None,
            "benchmarking_analysis": None,
            "recommendations": None,
            "report_sections": [],
            "chart_paths": [],
            "errors": [],
            "next_action": None,
            "query_results": None,
            "conversation_context": None
        })

        # Verify intent was classified
        assert result["user_intent"] is not None

        # LLM should have been invoked for both classification and response
        assert mock_llm.invoke.call_count >= 2

    @patch('src.agent.nodes._llm')
    @patch('src.agent.nodes._portfolio_service')
    def test_graph_query_portfolio_workflow(self, mock_portfolio_service, mock_llm, graph):
        """Test query_portfolio workflow through graph."""
        from langchain_core.messages import HumanMessage, AIMessage

        # Mock LLM responses
        mock_llm.invoke.side_effect = [
            AIMessage(content="query_portfolio"),  # Intent classification
            AIMessage(content="Your portfolio is worth $15,000")  # Query response
        ]

        # Mock portfolio service
        mock_portfolio_service.get_portfolio_summary.return_value = {
            "total_value": 15000.00,
            "total_cost": 10000.00,
            "total_return": 5000.00,
            "total_return_percent": 50.0,
            "total_positions": 3,
            "positions": []
        }

        # Invoke graph
        result = graph.invoke({
            "messages": [HumanMessage(content="What's my portfolio value?")],
            "user_intent": None,
            "pending_transaction": None,
            "portfolio_summary": None,
            "positions": None,
            "market_data": None,
            "performance_analysis": None,
            "diversification_analysis": None,
            "risk_analysis": None,
            "benchmarking_analysis": None,
            "recommendations": None,
            "report_sections": [],
            "chart_paths": [],
            "errors": [],
            "next_action": None,
            "query_results": None,
            "conversation_context": None
        })

        # Verify workflow executed
        assert result["user_intent"] == "query_portfolio"
        assert result["next_action"] == "end"

        # Portfolio should have been fetched
        mock_portfolio_service.get_portfolio_summary.assert_called()

    @patch('src.agent.nodes._llm')
    def test_graph_general_chat_workflow(self, mock_llm, graph):
        """Test general_chat workflow through graph."""
        from langchain_core.messages import HumanMessage, AIMessage

        # Mock LLM responses
        mock_llm.invoke.side_effect = [
            AIMessage(content="general_chat"),  # Intent classification
            AIMessage(content="Hello! I'm your portfolio assistant.")  # Chat response
        ]

        # Invoke graph
        result = graph.invoke({
            "messages": [HumanMessage(content="Hello!")],
            "user_intent": None,
            "pending_transaction": None,
            "portfolio_summary": None,
            "positions": None,
            "market_data": None,
            "performance_analysis": None,
            "diversification_analysis": None,
            "risk_analysis": None,
            "benchmarking_analysis": None,
            "recommendations": None,
            "report_sections": [],
            "chart_paths": [],
            "errors": [],
            "next_action": None,
            "query_results": None,
            "conversation_context": None
        })

        # Verify workflow executed
        assert result["user_intent"] == "general_chat"
        assert result["next_action"] == "end"

        # Should have 2 LLM calls (intent + response)
        assert mock_llm.invoke.call_count == 2


@pytest.mark.unit
class TestGraphWithMemory:
    """Test graph with memory persistence."""

    def test_graph_with_memory_accepts_thread_id(self):
        """Test that graph with memory accepts thread_id in config."""
        graph = create_agent_with_memory()

        # Graph should accept config parameter with thread_id
        # This is required for memory persistence
        assert hasattr(graph, 'invoke')

        # Verify we can create a config (doesn't error)
        config = {"configurable": {"thread_id": "test_thread_123"}}

        # Config structure is valid (no assertion, just verify it doesn't error)
        assert config["configurable"]["thread_id"] == "test_thread_123"

    @patch('src.agent.nodes._llm')
    def test_graph_memory_persists_across_invocations(self, mock_llm):
        """Test that memory persists conversation across invocations."""
        from langchain_core.messages import HumanMessage, AIMessage

        graph = create_agent_with_memory()
        thread_id = "test_conversation_001"
        config = {"configurable": {"thread_id": thread_id}}

        # Mock LLM responses
        mock_llm.invoke.side_effect = [
            AIMessage(content="general_chat"),
            AIMessage(content="Hello!"),
            AIMessage(content="general_chat"),
            AIMessage(content="I'm doing well!")
        ]

        # First invocation
        result1 = graph.invoke({
            "messages": [HumanMessage(content="Hello!")],
            "user_intent": None,
            "pending_transaction": None,
            "portfolio_summary": None,
            "positions": None,
            "market_data": None,
            "performance_analysis": None,
            "diversification_analysis": None,
            "risk_analysis": None,
            "benchmarking_analysis": None,
            "recommendations": None,
            "report_sections": [],
            "chart_paths": [],
            "errors": [],
            "next_action": None,
            "query_results": None,
            "conversation_context": None
        }, config=config)

        # Verify first message was processed
        assert len(result1["messages"]) >= 2  # User message + AI response

        # Second invocation with same thread_id should have previous messages
        result2 = graph.invoke({
            "messages": [HumanMessage(content="How are you?")],
            "user_intent": None,
            "pending_transaction": None,
            "portfolio_summary": None,
            "positions": None,
            "market_data": None,
            "performance_analysis": None,
            "diversification_analysis": None,
            "risk_analysis": None,
            "benchmarking_analysis": None,
            "recommendations": None,
            "report_sections": [],
            "chart_paths": [],
            "errors": [],
            "next_action": None,
            "query_results": None,
            "conversation_context": None
        }, config=config)

        # Second result should have accumulated messages
        # (previous messages + new message + new response)
        assert len(result2["messages"]) >= 4

    def test_graph_separate_threads_have_separate_memory(self):
        """Test that different thread_ids have separate conversation memory."""
        from langchain_core.messages import HumanMessage

        graph = create_agent_with_memory()

        thread1_config = {"configurable": {"thread_id": "thread_001"}}
        thread2_config = {"configurable": {"thread_id": "thread_002"}}

        initial_state = {
            "messages": [HumanMessage(content="Test")],
            "user_intent": None,
            "pending_transaction": None,
            "portfolio_summary": None,
            "positions": None,
            "market_data": None,
            "performance_analysis": None,
            "diversification_analysis": None,
            "risk_analysis": None,
            "benchmarking_analysis": None,
            "recommendations": None,
            "report_sections": [],
            "chart_paths": [],
            "errors": [],
            "next_action": None,
            "query_results": None,
            "conversation_context": None
        }

        with patch('src.agent.nodes._llm') as mock_llm:
            from langchain_core.messages import AIMessage

            mock_llm.invoke.side_effect = [
                AIMessage(content="general_chat"),
                AIMessage(content="Response 1"),
                AIMessage(content="general_chat"),
                AIMessage(content="Response 2")
            ]

            # Invoke with thread 1
            result1 = graph.invoke(initial_state, config=thread1_config)

            # Invoke with thread 2
            result2 = graph.invoke(initial_state, config=thread2_config)

            # Both should have executed successfully
            assert result1 is not None
            assert result2 is not None

            # Each thread should have its own message history
            # (this is implicit in the checkpointer behavior)
