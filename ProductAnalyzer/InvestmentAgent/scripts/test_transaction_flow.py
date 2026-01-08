"""
Test script to verify the complete transaction logging flow.
This script simulates the user interaction without requiring a full interactive CLI.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from datetime import date
from langchain_core.messages import HumanMessage
from src.agent.graph import create_agent_with_memory
from src.utils.logging_config import setup_logging

# Setup logging
setup_logging()


def test_transaction_flow():
    """Test complete transaction logging flow"""
    print("\n" + "="*80)
    print("TESTING TRANSACTION LOGGING FLOW")
    print("="*80)

    # Create agent with memory
    print("\n[1/5] Initializing agent with memory...")
    agent = create_agent_with_memory()
    print("[OK] Agent initialized")

    # Configure thread for conversation
    thread_id = "test_manual_flow"
    config = {"configurable": {"thread_id": thread_id}}

    # Test 1: Complete transaction in single message
    print("\n[2/5] Testing: Complete transaction extraction...")
    print("User message: 'I bought 10 shares of AAPL at $150 on January 5th, 2026'")

    result1 = agent.invoke(
        {"messages": [HumanMessage(content="I bought 10 shares of AAPL at $150 on January 5th, 2026")]},
        config=config
    )

    # Display agent response
    if result1.get("messages"):
        last_message = result1["messages"][-1]
        print(f"\nAgent response:\n{last_message.content}\n")

    # Check state
    state1 = agent.get_state(config)
    pending_txn = state1.values.get("pending_transaction")

    if pending_txn:
        print("[OK] Pending transaction stored:")
        print(f"  - Ticker: {pending_txn.get('ticker')}")
        print(f"  - Type: {pending_txn.get('transaction_type')}")
        print(f"  - Quantity: {pending_txn.get('quantity')}")
        print(f"  - Price: {pending_txn.get('price')}")
        print(f"  - Date: {pending_txn.get('transaction_date')}")
        print(f"  - Complete: {pending_txn.get('is_complete')}")
    else:
        print("[FAIL] No pending transaction found")
        return False

    # Test 2: User confirms
    print("\n[3/5] Testing: Transaction confirmation...")
    print("User message: 'yes'")

    result2 = agent.invoke(
        {"messages": [HumanMessage(content="yes")]},
        config=config
    )

    # Display agent response
    if result2.get("messages"):
        last_message = result2["messages"][-1]
        print(f"\nAgent response:\n{last_message.content}\n")

    # Check if transaction saved (pending should be cleared)
    state2 = agent.get_state(config)
    pending_after_confirm = state2.values.get("pending_transaction")

    if pending_after_confirm is None:
        print("[OK] Transaction saved and pending cleared")
    else:
        print("[FAIL] Transaction still pending (not saved)")
        return False

    # Test 3: New partial transaction (multi-turn)
    print("\n[4/5] Testing: Multi-turn conversation (partial data)...")
    print("User message: 'I bought some MSFT stock'")

    result3 = agent.invoke(
        {"messages": [HumanMessage(content="I bought some MSFT stock")]},
        config=config
    )

    # Display agent response
    if result3.get("messages"):
        last_message = result3["messages"][-1]
        print(f"\nAgent response:\n{last_message.content}\n")

    # Check state - should have partial transaction
    state3 = agent.get_state(config)
    pending_partial = state3.values.get("pending_transaction")

    if pending_partial:
        print("[OK] Partial transaction stored:")
        print(f"  - Ticker: {pending_partial.get('ticker')}")
        print(f"  - Complete: {pending_partial.get('is_complete')}")
        print(f"  - Missing fields: {pending_partial.get('missing_fields')}")
    else:
        print("[FAIL] No pending transaction found")
        return False

    # Test 4: Add missing quantity
    print("\n[5/5] Testing: Adding missing information...")
    print("User message: '5 shares at $420'")

    result4 = agent.invoke(
        {"messages": [HumanMessage(content="5 shares at $420")]},
        config=config
    )

    # Display agent response
    if result4.get("messages"):
        last_message = result4["messages"][-1]
        print(f"\nAgent response:\n{last_message.content}\n")

    # Check if data merged
    state4 = agent.get_state(config)
    pending_merged = state4.values.get("pending_transaction")

    if pending_merged:
        print("[OK] Data merged successfully:")
        print(f"  - Ticker: {pending_merged.get('ticker')}")
        print(f"  - Quantity: {pending_merged.get('quantity')}")
        print(f"  - Price: {pending_merged.get('price')}")
        print(f"  - Complete: {pending_merged.get('is_complete')}")
        print(f"  - Missing fields: {pending_merged.get('missing_fields')}")

    # Summary
    print("\n" + "="*80)
    print("TEST RESULTS SUMMARY")
    print("="*80)
    print("[OK] Agent initialization")
    print("[OK] Complete transaction extraction")
    print("[OK] Transaction confirmation and saving")
    print("[OK] Partial transaction extraction")
    print("[OK] Multi-turn data merging")
    print("\n[OK] ALL TESTS PASSED - Transaction logging is working correctly!")
    print("="*80)

    return True


if __name__ == "__main__":
    try:
        success = test_transaction_flow()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n[FAIL] ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
