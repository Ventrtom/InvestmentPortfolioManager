#!/usr/bin/env python
"""
Database Migration Script

This script ensures all database tables are created, including the UserPreferences table.
It's safe to run multiple times - existing tables won't be dropped.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.data.database import init_database
from src.services.preferences_service import PreferencesService
from loguru import logger


def migrate_database():
    """
    Run database migrations.

    This will:
    1. Create any missing tables (including UserPreferences)
    2. Initialize default preferences if they don't exist
    """
    logger.info("Starting database migration...")

    # Initialize database (creates missing tables)
    db = init_database(force_recreate=False)
    logger.success("Database schema updated - all tables created")

    # Verify UserPreferences table exists by creating default preferences
    logger.info("Verifying UserPreferences table...")
    preferences_service = PreferencesService(db.get_session())

    # This will create default preferences if they don't exist
    preferences = preferences_service.get_or_create_preferences("default")

    logger.success(f"UserPreferences table verified")
    logger.info(f"Current preferences:")
    logger.info(f"  - Risk tolerance: {preferences.risk_tolerance}")
    logger.info(f"  - Investment goals: {preferences.investment_goals}")
    logger.info(f"  - Base currency: {preferences.base_currency}")
    logger.info(f"  - Benchmark ticker: {preferences.benchmark_ticker}")

    logger.success("Database migration complete!")

    return True


if __name__ == "__main__":
    try:
        success = migrate_database()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
