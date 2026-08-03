# main.py - FastAPI app entrypoint with async lifespan and basic metrics

import resource  # Standard lib for memory and CPU usage
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import Base, engine, get_db

# Import routers
from src.routers import router

# Global for uptime tracking
start_time: Optional[datetime] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Tables managed by Alembic (create_all for dev; comment for prod)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    global start_time
    start_time = datetime.utcnow()
    print("🚀 App started!")
    yield
    # Shutdown: Clean up resources
    await engine.dispose()
    print("🔌 App shutdown - Engine disposed.")


# Create app with lifespan
app = FastAPI(title="SwiftGrab API", lifespan=lifespan)

# Include routers
app.include_router(router)  # Optional prefix for versioning

# Serve the static UI
STATIC_DIR = Path(__file__).parent / "static"


@app.get("/ui", response_class=FileResponse)
async def serve_ui():
    """Serve the SwiftGrab web UI."""
    return FileResponse(STATIC_DIR / "index.html")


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
        "database": {"status": db_status, "engine": "PostgreSQL (asyncpg)"},
        "endpoints": {"crawler": "/api/v1/crawler", "video_add": "/api/v1/video/add"},
    }


# Run with: uvicorn main:app --reload
