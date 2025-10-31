# main.py - FastAPI app entrypoint with async lifespan

from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from .db.database import engine, Base  # From your db.py

# Import routers/models as needed, e.g., from routers import api_router
# from models import *  # If defining models here or importing


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables if they don't exist (dev only; Alembic for prod)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("🚀 App started - Tables ready!")
    yield
    # Shutdown: Clean up resources
    await engine.dispose()
    print("🔌 App shutdown - Engine disposed.")


# Create app with lifespan
app = FastAPI(title="SwiftGrab API", lifespan=lifespan)

# Include routers (e.g., for video download endpoints)
# app.include_router(api_router, prefix="/api")


# Example root endpoint
@app.get("/")
async def root():
    return {"message": "SwiftGrab is grabbing videos swiftly!"}


# Run with: uvicorn main:app --reload
