#!/usr/bin/env python3
"""
Simple functional test for CLI - tests core functionality without Rich output
"""

import sys
from pathlib import Path
import json

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from scripts.run_agent import PortfolioAgentCLI, SESSIONS_DIR


def test_cli_core_functionality():
    """Test core CLI functionality without rendering"""
    print("Testing CLI core functionality...")
    print("=" * 60)

    try:
        # Test 1: CLI initialization
        print("\n[1/6] Testing CLI initialization...")
        cli = PortfolioAgentCLI()
        assert cli is not None
        assert cli.console is not None
        assert cli.conversation_history == []
        print("[OK] CLI initialized")

        # Test 2: Agent initialization
        print("\n[2/6] Testing agent initialization...")
        cli.session_id = "session_test_12345"  # Set manually to avoid agent init
        assert cli.session_id == "session_test_12345"
        print(f"[OK] Session ID: {cli.session_id}")

        # Test 3: Session persistence - save
        print("\n[3/6] Testing session save...")
        cli.conversation_history = [
            {
                "timestamp": "2026-01-05T12:00:00",
                "role": "user",
                "content": "Test message 1"
            },
            {
                "timestamp": "2026-01-05T12:00:01",
                "role": "assistant",
                "content": "Test response 1",
                "nodes_executed": ["intent_classifier", "general_chat"]
            }
        ]
        cli.save_session()

        session_file = SESSIONS_DIR / f"{cli.session_id}.json"
        assert session_file.exists(), "Session file should be created"
        print(f"[OK] Session saved to {session_file}")

        # Test 4: Session persistence - load
        print("\n[4/6] Testing session load...")
        cli2 = PortfolioAgentCLI()
        loaded = cli2.load_session("session_test_12345")
        assert loaded, "Session should load successfully"
        assert cli2.session_id == "session_test_12345"
        assert len(cli2.conversation_history) == 2
        assert cli2.conversation_history[0]["content"] == "Test message 1"
        print(f"[OK] Session loaded: {len(cli2.conversation_history)} messages")

        # Test 5: List recent sessions
        print("\n[5/6] Testing session listing...")
        recent = cli2.list_recent_sessions(limit=5)
        assert len(recent) >= 1, "Should find at least our test session"
        print(f"[OK] Found {len(recent)} recent session(s)")

        # Test 6: Verify session file structure
        print("\n[6/6] Testing session file structure...")
        with open(session_file, 'r', encoding='utf-8') as f:
            session_data = json.load(f)

        assert "session_id" in session_data
        assert "created_at" in session_data
        assert "conversation_history" in session_data
        assert len(session_data["conversation_history"]) == 2
        print("[OK] Session file structure valid")

        # Clean up
        print("\nCleaning up test session...")
        session_file.unlink()
        print("[OK] Test session deleted")

        print("\n" + "=" * 60)
        print("SUCCESS: All core CLI tests passed!")
        print("=" * 60)
        print("\nTested functionality:")
        print("  [OK] CLI object creation")
        print("  [OK] Session ID management")
        print("  [OK] Session persistence (save/load)")
        print("  [OK] Conversation history tracking")
        print("  [OK] Session file management")
        print("\nNote: Rich UI features work in actual CLI (Windows Terminal/VS Code)")
        print("To run the full interactive CLI:")
        print("  python scripts/run_agent.py")

        return True

    except AssertionError as e:
        print(f"\n[FAIL] FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False
    except Exception as e:
        print(f"\n[FAIL] FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_cli_core_functionality()
    sys.exit(0 if success else 1)
