#!/usr/bin/env python
"""
Test Realized Gains Tracking with FIFO

This script tests the realized gains calculation functionality using the
FIFO (First In First Out) method for cost basis calculation.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.transaction_service import TransactionService
from src.services.portfolio_service import PortfolioService
from src.data.database import get_database
from loguru import logger


def test_fifo_realized_gains():
    """Test FIFO realized gains calculation with a realistic scenario"""
    print("\n" + "="*80)
    print("TEST: REALIZED GAINS WITH FIFO CALCULATION")
    print("="*80)

    # Initialize services
    transaction_service = TransactionService()
    portfolio_service = PortfolioService()

    # Test ticker
    ticker = "TEST"

    print(f"\n[1/6] Setting up test scenario for {ticker}...")
    print("Scenario:")
    print("  - Buy 100 shares at $10 on Jan 1")
    print("  - Buy 50 shares at $12 on Jan 15")
    print("  - Buy 75 shares at $15 on Feb 1")
    print("  - Sell 120 shares at $20 on Mar 1")
    print("Expected FIFO matching:")
    print("  - First 100 shares from Buy #1 at $10")
    print("  - Next 20 shares from Buy #2 at $12")

    try:
        # Clean up any existing TEST transactions
        print("\n[2/6] Cleaning up existing test data...")
        with get_database().session_scope() as session:
            from src.data.repositories import TransactionRepository, PositionRepository
            existing_txns = TransactionRepository.get_all(session, ticker=ticker, limit=1000)
            for txn in existing_txns:
                TransactionRepository.delete(session, txn.id)
            position = PositionRepository.get_by_ticker(session, ticker)
            if position:
                PositionRepository.delete(session, position.id)
        print("[OK] Test data cleaned")

        # Create test transactions
        print("\n[3/6] Creating test transactions...")

        # Buy 100 @ $10 on Jan 1, 2025
        txn1 = transaction_service.add_transaction(
            ticker=ticker,
            transaction_type="BUY",
            quantity=100,
            price=10.0,
            transaction_date="2025-01-01",
            fees=5.0
        )
        print(f"[OK] Buy #1: 100 shares @ $10.00 (ID: {txn1['id']})")

        # Buy 50 @ $12 on Jan 15, 2025
        txn2 = transaction_service.add_transaction(
            ticker=ticker,
            transaction_type="BUY",
            quantity=50,
            price=12.0,
            transaction_date="2025-01-15",
            fees=2.5
        )
        print(f"[OK] Buy #2: 50 shares @ $12.00 (ID: {txn2['id']})")

        # Buy 75 @ $15 on Feb 1, 2025
        txn3 = transaction_service.add_transaction(
            ticker=ticker,
            transaction_type="BUY",
            quantity=75,
            price=15.0,
            transaction_date="2025-02-01",
            fees=3.75
        )
        print(f"[OK] Buy #3: 75 shares @ $15.00 (ID: {txn3['id']})")

        # Check position before sell
        print("\n[4/6] Checking position after buys...")
        portfolio = portfolio_service.get_portfolio_summary()
        test_position = next((p for p in portfolio['positions'] if p['ticker'] == ticker), None)

        if test_position:
            print(f"[OK] Position: {test_position['quantity']} shares")
            print(f"     Average cost: ${test_position['avg_cost_basis']:.2f}")
            print(f"     Total cost: ${test_position['total_cost']:.2f}")
        else:
            print("[FAIL] Position not found after buys")
            return False

        # Sell 120 @ $20 on Mar 1, 2025
        print("\n[5/6] Executing SELL transaction...")
        print("     Selling 120 shares @ $20.00")

        txn4 = transaction_service.add_transaction(
            ticker=ticker,
            transaction_type="SELL",
            quantity=120,
            price=20.0,
            transaction_date="2025-03-01",
            fees=6.0
        )
        print(f"[OK] Sell: 120 shares @ $20.00 (ID: {txn4['id']})")

        # Check realized gain in transaction notes
        if txn4.get('notes') and 'Realized gain:' in txn4['notes']:
            print(f"[OK] Realized gain recorded in notes: {txn4['notes']}")
        else:
            print("[INFO] Realized gain not yet in notes (will be added on commit)")

        # Calculate total realized gains
        print("\n[6/6] Calculating total realized gains...")
        total_realized_gains = transaction_service.get_total_realized_gains(ticker)

        print(f"\n[OK] Total realized gains for {ticker}: ${total_realized_gains:.2f}")

        # Calculate expected gain manually for verification
        print("\n" + "-"*80)
        print("MANUAL VERIFICATION:")
        print("-"*80)

        # FIFO matching:
        # 100 shares from Buy #1: cost = 100 * $10 + $5 fees = $1,005
        # 20 shares from Buy #2: cost = 20 * $12 + (2.5 * 20/50) fees = $241
        cost_from_buy1 = 100 * 10.0 + 5.0  # $1,005
        cost_per_share_buy2 = 12.0 + (2.5 / 50)  # $12.05
        cost_from_buy2 = 20 * cost_per_share_buy2  # $241

        total_cost_basis = cost_from_buy1 + cost_from_buy2  # $1,246
        proceeds = (120 * 20.0) - 6.0  # $2,394
        expected_gain = proceeds - total_cost_basis  # $1,148

        print(f"Cost basis (FIFO):")
        print(f"  - 100 shares from Buy #1: ${cost_from_buy1:.2f}")
        print(f"  - 20 shares from Buy #2: ${cost_from_buy2:.2f}")
        print(f"  - Total cost basis: ${total_cost_basis:.2f}")
        print(f"\nProceeds: ${proceeds:.2f} (120 * $20 - $6 fees)")
        print(f"Expected realized gain: ${expected_gain:.2f}")
        print(f"Calculated realized gain: ${total_realized_gains:.2f}")

        # Verify within tolerance
        difference = abs(expected_gain - total_realized_gains)
        if difference < 0.01:  # $0.01 tolerance
            print(f"\n[OK] MATCH! Difference: ${difference:.4f}")
            test_passed = True
        else:
            print(f"\n[FAIL] MISMATCH! Difference: ${difference:.2f}")
            test_passed = False

        # Check remaining position
        portfolio = portfolio_service.get_portfolio_summary()
        test_position = next((p for p in portfolio['positions'] if p['ticker'] == ticker), None)

        print("\n" + "-"*80)
        print("REMAINING POSITION:")
        print("-"*80)
        if test_position:
            print(f"Shares remaining: {test_position['quantity']}")
            print(f"Expected remaining: 105 (225 - 120)")
            print(f"Average cost: ${test_position['avg_cost_basis']:.2f}")
        else:
            print("[WARN] Position closed")

        return test_passed

    except Exception as e:
        print(f"\n[FAIL] Error during test: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_multiple_sells():
    """Test multiple SELL transactions and total realized gains"""
    print("\n" + "="*80)
    print("TEST: MULTIPLE SELLS AND TOTAL REALIZED GAINS")
    print("="*80)

    transaction_service = TransactionService()
    ticker = "MSELL"

    try:
        print("\n[1/3] Cleaning up test data...")
        with get_database().session_scope() as session:
            from src.data.repositories import TransactionRepository, PositionRepository
            existing_txns = TransactionRepository.get_all(session, ticker=ticker, limit=1000)
            for txn in existing_txns:
                TransactionRepository.delete(session, txn.id)
            position = PositionRepository.get_by_ticker(session, ticker)
            if position:
                PositionRepository.delete(session, position.id)
        print("[OK] Test data cleaned")

        print("\n[2/3] Creating transactions...")
        # Buy 200 @ $50
        transaction_service.add_transaction(ticker=ticker, transaction_type="BUY", quantity=200, price=50.0, transaction_date="2025-01-01")
        print("[OK] Buy: 200 @ $50")

        # Sell 50 @ $60 (gain: $500)
        transaction_service.add_transaction(ticker=ticker, transaction_type="SELL", quantity=50, price=60.0, transaction_date="2025-02-01")
        print("[OK] Sell #1: 50 @ $60")

        # Sell 50 @ $55 (gain: $250)
        transaction_service.add_transaction(ticker=ticker, transaction_type="SELL", quantity=50, price=55.0, transaction_date="2025-03-01")
        print("[OK] Sell #2: 50 @ $55")

        print("\n[3/3] Calculating total realized gains...")
        total_gains = transaction_service.get_total_realized_gains(ticker)
        expected_gains = (50 * 60 - 50 * 50) + (50 * 55 - 50 * 50)  # $500 + $250 = $750

        print(f"\nTotal realized gains: ${total_gains:.2f}")
        print(f"Expected: ${expected_gains:.2f}")

        if abs(total_gains - expected_gains) < 0.01:
            print("[OK] PASS")
            return True
        else:
            print("[FAIL] FAIL")
            return False

    except Exception as e:
        print(f"\n[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all realized gains tests"""
    print("="*80)
    print("REALIZED GAINS TRACKING TESTS")
    print("="*80)

    results = []

    # Test 1: FIFO calculation
    print("\n\nTEST 1: FIFO CALCULATION")
    results.append(("FIFO Calculation", test_fifo_realized_gains()))

    # Test 2: Multiple sells
    print("\n\nTEST 2: MULTIPLE SELLS")
    results.append(("Multiple Sells", test_multiple_sells()))

    # Summary
    print("\n\n" + "="*80)
    print("TEST RESULTS SUMMARY")
    print("="*80)

    all_passed = True
    for test_name, passed in results:
        status = "[OK] PASS" if passed else "[FAIL] FAIL"
        print(f"{status} - {test_name}")
        if not passed:
            all_passed = False

    if all_passed:
        print("\n[OK] ALL TESTS PASSED!")
        print("="*80)
        return True
    else:
        print("\n[FAIL] SOME TESTS FAILED")
        print("="*80)
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
