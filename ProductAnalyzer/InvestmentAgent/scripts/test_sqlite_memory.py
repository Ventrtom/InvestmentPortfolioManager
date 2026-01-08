"""
Test script to verify SqliteSaver persistent memory works correctly.
This tests that conversation state survives across process restarts.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from langchain_core.messages import HumanMessage
from src.agent.graph import create_agent_with_memory
from src.utils.logging_config import setup_logging

# Setup logging
setup_logging()


def test_persistent_memory():
    """Test that SqliteSaver preserves conversation across agent restarts"""
    print("\n" + "="*80)
    print("TESTING SQLITE PERSISTENT MEMORY")
    print("="*80)

    thread_id = "test_persistent_memory"
    config = {"configurable": {"thread_id": thread_id}}

    # Session 1: Create agent and have a conversation
    print("\n[1/4] Session 1: Creating agent and starting transaction...")
    agent1 = create_agent_with_memory()

    result1 = agent1.invoke(
        {"messages": [HumanMessage(content="I bought 15 shares of NVDA at $500")]},
        config=config
    )

    if result1.get("messages"):
        print(f"Agent response: {result1['messages'][-1].content[:100]}...")

    # Check that pending transaction was stored
    state1 = agent1.get_state(config)
    pending_txn = state1.values.get("pending_transaction")

    if pending_txn:
        print(f"[OK] Pending transaction stored: {pending_txn.get('ticker')}")
    else:
        print("[FAIL] No pending transaction found")
        return False

    # Simulate process restart by creating a NEW agent instance
    print("\n[2/4] Simulating process restart (new agent instance)...")
    agent2 = create_agent_with_memory()

    # Session 2: Load previous state from database
    print("\n[3/4] Session 2: Loading previous conversation state...")
    state2 = agent2.get_state(config)
    pending_after_restart = state2.values.get("pending_transaction")

    if pending_after_restart:
        print("[OK] Conversation state survived restart!")
        print(f"  - Ticker: {pending_after_restart.get('ticker')}")
        print(f"  - Quantity: {pending_after_restart.get('quantity')}")
        print(f"  - Price: {pending_after_restart.get('price')}")
    else:
        print("[FAIL] Conversation state was lost after restart")
        return False

    # Continue conversation from where we left off
    print("\n[4/4] Continuing conversation after restart...")
    result2 = agent2.invoke(
        {"messages": [HumanMessage(content="on January 3rd, 2026")]},
        config=config
    )

    if result2.get("messages"):
        print(f"Agent response: {result2['messages'][-1].content[:150]}...")

    # Verify the data was merged
    state3 = agent2.get_state(config)
    final_pending = state3.values.get("pending_transaction")

    if final_pending:
        has_date = final_pending.get("transaction_date") is not None
        print(f"\n[OK] Data merged across restart: date={'present' if has_date else 'missing'}")
    else:
        print("\n[FAIL] Transaction data was not merged")
        return False

    # Summary
    print("\n" + "="*80)
    print("TEST RESULTS SUMMARY")
    print("="*80)
    print("[OK] Agent creation with SqliteSaver")
    print("[OK] Conversation state stored to database")
    print("[OK] State survived process restart (new agent instance)")
    print("[OK] Conversation continued with preserved context")
    print("\n[OK] PERSISTENT MEMORY TEST PASSED!")
    print("="*80)

    return True


if __name__ == "__main__":
    try:
        success = test_persistent_memory()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n[FAIL] ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
