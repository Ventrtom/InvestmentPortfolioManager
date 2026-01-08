"""
Test integration of the complete agent workflow.
Tests the newly connected recommendation, visualization, and reporting nodes.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from loguru import logger
from langchain_core.messages import HumanMessage

# Configure logging
logger.remove()  # Remove default handler
logger.add(sys.stderr, level="INFO")

from src.agent.graph import create_agent_with_memory


def test_report_generation_workflow():
    """
    Test the complete report generation workflow:
    1. Intent classification → generate_report
    2. Portfolio fetch → Market data → Analysis nodes
    3. Recommendations → Visualization → Report assembly
    """
    logger.info("=" * 80)
    logger.info("Testing Complete Report Generation Workflow")
    logger.info("=" * 80)

    try:
        # Create agent with persistent memory
        logger.info("\nStep 1: Initializing agent...")
        agent = create_agent_with_memory()
        logger.success("Agent initialized successfully")

        # Create test message requesting a report
        logger.info("\nStep 2: Requesting portfolio report...")
        test_message = HumanMessage(content="Generate a complete portfolio report for me")

        # Configure session
        config = {
            "configurable": {
                "thread_id": "test_integration_session"
            }
        }

        # Invoke the agent
        logger.info("\nStep 3: Running agent workflow...")
        logger.info("This will execute:")
        logger.info("  - Intent classification")
        logger.info("  - Portfolio data fetch")
        logger.info("  - Market data retrieval")
        logger.info("  - Performance analysis")
        logger.info("  - Diversification analysis")
        logger.info("  - Risk analysis")
        logger.info("  - AI recommendation generation")
        logger.info("  - Chart visualization")
        logger.info("  - Report assembly")
        logger.info("")

        result = agent.invoke(
            {"messages": [test_message]},
            config=config
        )

        # Check results
        logger.info("\nStep 4: Validating results...")

        state = result
        logger.info(f"\nFinal State Keys: {list(state.keys())}")

        # Check for recommendations
        if "recommendations" in state and state["recommendations"]:
            logger.success(f"✓ Recommendations generated: {len(state['recommendations'])} recommendations")
        else:
            logger.warning("✗ No recommendations found in state")

        # Check for charts
        if "chart_paths" in state and state["chart_paths"]:
            logger.success(f"✓ Charts generated: {len(state['chart_paths'])} charts")
            for chart in state["chart_paths"]:
                logger.info(f"  - {chart}")
        else:
            logger.warning("✗ No charts found in state")

        # Check for report
        if "report_sections" in state and state["report_sections"]:
            logger.success(f"✓ Report assembled: {state['report_sections'][0]}")
        else:
            logger.warning("✗ No report found in state")

        # Check for errors
        if "errors" in state and state["errors"]:
            logger.warning(f"\n⚠ Errors encountered: {len(state['errors'])}")
            for error in state["errors"]:
                logger.warning(f"  - {error}")
        else:
            logger.success("\n✓ No errors encountered")

        # Check messages
        if "messages" in state:
            logger.info(f"\nFinal message count: {len(state['messages'])}")
            if state["messages"]:
                last_message = state["messages"][-1]
                logger.info(f"\nLast message:")
                logger.info(f"{last_message.content[:500]}...")

        logger.info("\n" + "=" * 80)
        logger.success("Integration test completed!")
        logger.info("=" * 80)

        return True

    except Exception as e:
        logger.error(f"\n❌ Integration test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


def test_query_portfolio_workflow():
    """
    Test simpler query workflow to verify basic functionality.
    """
    logger.info("\n" + "=" * 80)
    logger.info("Testing Portfolio Query Workflow")
    logger.info("=" * 80)

    try:
        # Create agent
        logger.info("\nInitializing agent...")
        agent = create_agent_with_memory()

        # Query portfolio
        logger.info("\nQuerying portfolio...")
        test_message = HumanMessage(content="What's my current portfolio value?")

        config = {
            "configurable": {
                "thread_id": "test_query_session"
            }
        }

        result = agent.invoke(
            {"messages": [test_message]},
            config=config
        )

        logger.info(f"\nResult keys: {list(result.keys())}")

        if "messages" in result and result["messages"]:
            last_message = result["messages"][-1]
            logger.success(f"\nAgent response:\n{last_message.content}")

        logger.success("\nQuery workflow test completed!")
        return True

    except Exception as e:
        logger.error(f"\n❌ Query workflow test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


if __name__ == "__main__":
    logger.info("Starting integration tests...\n")

    # Run tests
    test1_passed = test_query_portfolio_workflow()
    test2_passed = test_report_generation_workflow()

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("TEST SUMMARY")
    logger.info("=" * 80)
    logger.info(f"Query Portfolio Workflow: {'✓ PASSED' if test1_passed else '✗ FAILED'}")
    logger.info(f"Report Generation Workflow: {'✓ PASSED' if test2_passed else '✗ FAILED'}")

    if test1_passed and test2_passed:
        logger.success("\n🎉 All integration tests passed!")
        sys.exit(0)
    else:
        logger.error("\n❌ Some integration tests failed")
        sys.exit(1)
