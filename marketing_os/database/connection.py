"""Database connection and session management for marketing-os."""

import os
from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
try:
    from sqlalchemy.pool import QueuePool
except ImportError:
    QueuePool = None
from .models import Base
from ..utils.env import get_env

# Global engine and session factory
_engine = None
_SessionLocal = None


def get_database_url() -> str:
    """
    Get database URL from environment variables.
    
    Returns:
        Database connection URL
    """
    # Try to get DATABASE_URL first, fallback to individual components
    database_url = get_env("DATABASE_URL", required=False)
    
    if database_url:
        return database_url
    
    # Fallback to constructing from individual components
    db_host = get_env("DB_HOST", required=False, default="localhost")
    db_port = get_env("DB_PORT", required=False, default="5432")
    db_name = get_env("DB_NAME", required=False, default="marketing_os")
    db_user = get_env("DB_USER", required=False, default="postgres")
    db_password = get_env("DB_PASSWORD", required=False, default="")
    
    # For development, fallback to SQLite if PostgreSQL is not configured
    if not get_env("DB_HOST", required=False) and not get_env("DATABASE_URL", required=False):
        sqlite_path = get_env("SQLITE_DB_PATH", required=False, default="./marketing_os.db")
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"PostgreSQL not configured, using SQLite database at {sqlite_path}")
        return f"sqlite:///{sqlite_path}"
    
    return f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"


def get_engine():
    """
    Get or create the database engine.
    
    Returns:
        SQLAlchemy engine instance
    """
    global _engine
    
    if _engine is None:
        database_url = get_database_url()
        
        # Configure engine based on database type
        if database_url.startswith("sqlite"):
            # SQLite doesn't support connection pooling
            _engine = create_engine(
                database_url,
                echo=get_env("DB_ECHO", required=False, default="false").lower() == "true",
                connect_args={"check_same_thread": False}  # Allow multithreaded access
            )
        else:
            # PostgreSQL with connection pooling
            pool_kwargs = {
                "pool_pre_ping": True,  # Verify connections before using
                "echo": get_env("DB_ECHO", required=False, default="false").lower() == "true",
            }
            if QueuePool:
                pool_kwargs["poolclass"] = QueuePool
                pool_kwargs["pool_size"] = 5
                pool_kwargs["max_overflow"] = 10
            
            _engine = create_engine(database_url, **pool_kwargs)
        
        # Add event listeners for connection management
        @event.listens_for(_engine, "connect")
        def receive_connect(dbapi_connection, connection_record):
            """Log new database connections."""
            import logging
            logger = logging.getLogger(__name__)
            logger.debug("New database connection established")
    
    return _engine


def get_session_factory():
    """
    Get or create the session factory.
    
    Returns:
        SQLAlchemy session factory
    """
    global _SessionLocal
    
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """
    Dependency for getting database sessions in FastAPI.
    
    Yields:
        Database session
    """
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """
    Context manager for database sessions outside of FastAPI.
    
    Yields:
        Database session
    """
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    """
    Initialize the database by creating all tables.
    
    This should be called on application startup.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        engine = get_engine()
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


def drop_db() -> None:
    """
    Drop all database tables.
    
    WARNING: This will delete all data! Use with caution.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        engine = get_engine()
        Base.metadata.drop_all(bind=engine)
        logger.warning("All database tables dropped")
    except Exception as e:
        logger.error(f"Failed to drop database tables: {e}")
        raise


def check_db_connection() -> bool:
    """
    Check if database connection is working.
    
    Returns:
        True if connection works, False otherwise
    """
    import logging
    from sqlalchemy import text
    logger = logging.getLogger(__name__)
    
    try:
        engine = get_engine()
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.debug("Database connection check successful")
        return True
    except Exception as e:
        logger.error(f"Database connection check failed: {e}")
        return False


# Expose engine for migrations
def engine():
    """Get the database engine for external use (e.g., migrations)."""
    return get_engine()