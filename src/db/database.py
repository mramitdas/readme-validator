import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from typing import AsyncGenerator

# Database URL - Load from environment for security (e.g., via .env file)
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "sqlite+aiosqlite:///./swiftgrab.db"
)

# Async engine for SQLite - no connection pooling needed
engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    echo=False,
    future=True,
)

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