#!/usr/bin/env python3
"""
Database initialization script.
Run this to create the database schema.
"""

import sys
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from app.models.database import init_database, drop_all_tables
from app.utils.logger import setup_logger
from config.settings import DATA_DIR, DATABASE_PATH

logger = setup_logger(__name__)


def main():
    """Initialize the database."""
    logger.info("Starting database initialization...")

    # Create data directory if it doesn't exist
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Check if database already exists
    if DATABASE_PATH.exists():
        response = input(f"Database already exists at {DATABASE_PATH}. "
                        "Do you want to drop all tables and recreate? (yes/no): ")
        if response.lower() in ['yes', 'y']:
            logger.info("Dropping existing tables...")
            drop_all_tables()
        else:
            logger.info("Keeping existing tables...")

    # Initialize database
    init_database()
    logger.info(f"Database initialized successfully at {DATABASE_PATH}")


if __name__ == "__main__":
    main()
