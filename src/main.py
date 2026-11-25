# main.py - FastAPI app entrypoint with async lifespan and basic metrics

import asyncio
import resource  # Standard lib for memory and CPU usage
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.database import AsyncSessionLocal, engine, Base, get_db
from src.services.downloader.core import drain_status_events, recover_pending_downloads
from src.services.settings import load_into_memory

# Import routers
from src.routers import router

# Global for uptime tracking
start_time: Optional[datetime] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create all tables via SQLAlchemy metadata (no Alembic needed)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("🚀 App started!")

    # Load persisted runtime settings (DB overrides on top of env defaults)
    async with AsyncSessionLocal() as session:
        await load_into_memory(session)

    # Re-enqueue URLs that were still Pending from a previous run, then keep a
    # background task persisting terminal download statuses back to the DB.
    await recover_pending_downloads()
    status_drain_task = asyncio.create_task(drain_status_events())

    global start_time
    start_time = datetime.utcnow()
    print("🚀 App started!")
    yield
    # Shutdown: Clean up resources
    status_drain_task.cancel()
    await engine.dispose()
    print("🔌 App shutdown - Engine disposed.")


# Create app with lifespan
app = FastAPI(title="SwiftGrab API", lifespan=lifespan)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Return a CORS-aware 500 so the browser sees an API error, not a network failure."""
    origin = request.headers.get("origin")
    headers = {"Vary": "Origin"}
    if origin:
        headers["Access-Control-Allow-Origin"] = origin
    return JSONResponse(
        status_code=500, content={"detail": "Internal server error"}, headers=headers
    )


# Include routers
app.include_router(router)  # Optional prefix for versioning


# Example root endpoint
@app.get("/", status_code=200)
async def health_check(db: AsyncSession = Depends(get_db)):
    """
    Detailed health check for SwiftGrab API.
    """
    # Optional: Quick DB ping
    try:
        await db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    # Calculate uptime
    if start_time:
        uptime_delta = datetime.utcnow() - start_time
        uptime_seconds = int(uptime_delta.total_seconds())
        uptime_hms = f"{uptime_seconds // 3600}h {(uptime_seconds % 3600) // 60}m {uptime_seconds % 60}s"
    else:
        uptime_hms = "N/A"

    # Basic metrics: Memory (RSS in MB) and CPU (user + system time in seconds)
    rusage = resource.getrusage(resource.RUSAGE_SELF)
    memory_mb = rusage.ru_maxrss / 1024  # RSS memory in MB
    cpu_time = rusage.ru_utime + rusage.ru_stime  # Cumulative CPU time in seconds

    return {
        "status": "healthy",
        "service": "SwiftGrab API",
        "version": "1.0.0",  # Bump as needed
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "uptime": uptime_hms,  # Human-readable uptime
        "memory_mb": round(memory_mb, 2),
        "cpu_time_seconds": round(cpu_time, 2),  # Cumulative CPU time
        "database": {"status": db_status, "engine": "SQLite (aiosqlite)"},
        "endpoints": {"crawler": "/api/v1/crawler", "video_add": "/api/v1/video/add"},
    }


# Run with: uvicorn main:app --reload
