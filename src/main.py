# main.py - FastAPI app entrypoint with async lifespan

from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import engine, Base  # From your db.py (adjusted import)

# Import routers
from src.routers.crawler import router as crawler_router  # Crawler endpoints


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Tables managed by Alembic (create_all commented for prod/dev consistency)
    # async with engine.begin() as conn:
    #     await conn.run_sync(Base.metadata.create_all)
    print("🚀 App started!")
    yield
    # Shutdown: Clean up resources
    await engine.dispose()
    print("🔌 App shutdown - Engine disposed.")


# Create app with lifespan
app = FastAPI(title="SwiftGrab API", lifespan=lifespan)

# Include routers
app.include_router(crawler_router, prefix="/api/v1")  # Optional prefix for versioning


# Example root endpoint
@app.get("/")
async def root():
    return {"message": "SwiftGrab is grabbing videos swiftly!"}


# Run with: uvicorn main:app --reload
