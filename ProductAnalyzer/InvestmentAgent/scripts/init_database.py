#!/usr/bin/env python
"""
Database initialization script.
Creates database tables and optionally loads sample data.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.database import init_database
from src.utils.logging_config import get_logger
from config.settings import app_settings

logger = get_logger(__name__)


def main():
    """Initialize the database."""
    logger.info("Starting database initialization...")
    logger.info(f"Database path: {app_settings.database_path}")

    try:
        # Initialize database (create tables)
        db = init_database(force_recreate=False)
        logger.success("Database initialized successfully!")

        # Print database info
        db_path = Path(app_settings.database_path)
        if db_path.exists():
            size_kb = db_path.stat().st_size / 1024
            logger.info(f"Database file size: {size_kb:.2f} KB")

        logger.info("Database is ready to use.")
        logger.info("You can now:")
        logger.info("  1. Start logging transactions")
        logger.info("  2. Import data from Google Sheets")
        logger.info("  3. Generate portfolio reports")

    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        logger.exception("Full error:")
        sys.exit(1)


if __name__ == "__main__":
    main()
