import os
from pathlib import Path
from typing import AsyncGenerator

from dotenv import load_dotenv
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.ext.declarative import declarative_base

# Loaded here too so a DATABASE_URL in .env applies regardless of import order.
load_dotenv()

# Database URL. Defaults to a fixed location in the user's home directory so the
# file is independent of the working directory; DATABASE_URL overrides it (used
# by Docker and other deployments).
_DEFAULT_DB_PATH = Path.home() / "swiftgrab.db"
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite+aiosqlite:///{_DEFAULT_DB_PATH}",
)

# Async engine for SQLite - no connection pooling needed
engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    echo=False,
    future=True,
)


@event.listens_for(engine.sync_engine, "connect")
def _set_sqlite_pragmas(dbapi_connection, connection_record):
    """Tune SQLite for concurrent web-server access.

    The default rollback journal serialises readers against the single writer,
    so a status write issued while a download is in flight blocks until the
    read transaction that started it finishes. WAL lets readers and the writer
    proceed concurrently, and busy_timeout makes a contended write wait its
    turn instead of failing immediately.
    """
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.execute("PRAGMA synchronous=NORMAL")
    finally:
        cursor.close()


# Async session factory
AsyncSessionLocal = async_sessionmaker(
    autocommit=False, autoflush=False, bind=engine, class_=AsyncSession
)

# Base class for models (unchanged - works with SQLite)
Base = declarative_base()


# Async dependency to get DB session (use in FastAPI routes)
async def get_db() -> AsyncGenerator:
    async with AsyncSessionLocal() as session:
        yield session
