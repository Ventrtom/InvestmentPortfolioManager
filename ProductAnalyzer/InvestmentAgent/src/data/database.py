"""
Database connection and session management.
Provides SQLAlchemy engine and session factory.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
from pathlib import Path
import sqlite3

from .models import Base
from config.settings import settings


class Database:
    """Database connection manager."""

    def __init__(self, db_path: str = None):
        """
        Initialize database connection.

        Args:
            db_path: Path to SQLite database file. If None, uses settings.
        """
        if db_path is None:
            db_path = settings.DATABASE_PATH

        # Ensure database directory exists
        db_file = Path(db_path)
        db_file.parent.mkdir(parents=True, exist_ok=True)

        # Create SQLAlchemy engine
        # Use StaticPool for SQLite to avoid connection issues
        self.db_path = db_path
        self.engine = create_engine(
            f'sqlite:///{db_path}',
            connect_args={'check_same_thread': False},
            poolclass=StaticPool,
            echo=False  # Set to True for SQL query debugging
        )

        # Enable foreign keys for SQLite
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_conn, connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        # Create session factory
        self.SessionLocal = scoped_session(
            sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
        )

    def create_tables(self):
        """Create all tables defined in models."""
        Base.metadata.create_all(bind=self.engine)

    def drop_tables(self):
        """Drop all tables. Use with caution!"""
        Base.metadata.drop_all(bind=self.engine)

    def get_session(self):
        """Get a new database session."""
        return self.SessionLocal()

    @contextmanager
    def session_scope(self):
        """
        Provide a transactional scope around a series of operations.

        Usage:
            with db.session_scope() as session:
                session.add(obj)
                session.commit()
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def execute_sql_file(self, sql_file_path: str):
        """
        Execute SQL commands from a file.

        Args:
            sql_file_path: Path to SQL file
        """
        with open(sql_file_path, 'r', encoding='utf-8') as f:
            sql_script = f.read()

        # Use raw sqlite3 connection for executing .sql files
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.executescript(sql_script)
        conn.commit()
        conn.close()

    def close(self):
        """Close database connections."""
        self.SessionLocal.remove()
        self.engine.dispose()


# Global database instance
_db_instance = None


def get_database() -> Database:
    """
    Get global database instance (singleton pattern).

    Returns:
        Database instance
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance


def get_session():
    """
    Get a new database session.

    Usage:
        session = get_session()
        try:
            # Use session
            session.add(obj)
            session.commit()
        finally:
            session.close()
    """
    db = get_database()
    return db.get_session()


@contextmanager
def session_scope():
    """
    Provide a transactional scope.

    Usage:
        with session_scope() as session:
            session.add(obj)
    """
    db = get_database()
    with db.session_scope() as session:
        yield session


def init_database(force_recreate: bool = False):
    """
    Initialize database with schema.

    Args:
        force_recreate: If True, drop all tables and recreate
    """
    db = get_database()

    if force_recreate:
        db.drop_tables()

    # Create tables using SQLAlchemy models
    db.create_tables()

    # Optionally execute init_schema.sql for additional setup
    # (triggers, indexes not covered by SQLAlchemy)
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent
    schema_file = project_root / "src" / "data" / "migrations" / "init_schema.sql"

    if schema_file.exists() and force_recreate:
        db.execute_sql_file(str(schema_file))

    return db
