import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from typing import AsyncGenerator

# Database URL - Load from environment for security (e.g., via .env file)
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql+asyncpg://postgres:admin@localhost:5432/SwiftGrab"
)

# Performance-tuned async engine with connection pooling
# Tune based on load: pool_size for baseline connections, max_overflow for bursts
engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_size=10,           # Baseline for moderate traffic (adjust via monitoring)
    max_overflow=20,        # Allows bursts up to 30 total connections
    pool_pre_ping=True,     # Validates connections (overhead but prevents errors)
    pool_recycle=1800,      # Recycle every 30 min (PostgreSQL default timeout ~1hr)
    echo=False,             # Set to True for SQL logging (dev only)
    future=True,            # Enables SQLAlchemy 2.0 style (future-proof)
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    autocommit=False, autoflush=False, bind=engine, class_=AsyncSession
)

# Base class for models (unchanged - works with async)
Base = declarative_base()

# Async dependency to get DB session (use in FastAPI routes)
async def get_db() -> AsyncGenerator:
    async with AsyncSessionLocal() as session:
        yield session