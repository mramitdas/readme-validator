# src/routers/crawler.py - FastAPI router for domain crawler endpoints

import time
import uuid

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Body,
    Depends,
    HTTPException,
    Path,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db
from src.schemas.milfnut import MilfNutCrawlerPayload, MilfNutCrawlerUrlPayload

from .utils import background_crawler, background_crawler_url, crawler_jobs

router = APIRouter(prefix="/crawler", tags=["crawler"])


@router.post("/milfnut", status_code=202)
async def milfnut_crawler(
    background_tasks: BackgroundTasks,
    payload: MilfNutCrawlerPayload = Body(
        ..., description="Keyword-target map for milfnut crawler"
    ),
    db: AsyncSession = Depends(get_db),
):
    """Start the milfnut crawler in the background using keyword-target map."""
    target_domain = "milfnut"

    # Create a unique job ID
    job_id = str(uuid.uuid4())
    crawler_jobs[job_id] = {
        "status": "pending",
        "target": target_domain,
        "payload": payload.dict(),  # Store the map for background use
        "result": None,
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    # Add to background tasks (runs after response)
    background_tasks.add_task(
        background_crawler, job_id, target_domain, None
    )  # No target_url for milfnut

    return {
        "message": "Milfnut crawler started",
        "job_id": job_id,
        "target": target_domain,
        "keywords": list(payload.target.keys()),
    }


@router.post("/milfnut/url", status_code=202)
async def milfnut_crawler_url(
    background_tasks: BackgroundTasks,
    payload: MilfNutCrawlerUrlPayload = Body(
        ..., description="Search URL to crawl for milfnut"
    ),
):
    """
    Start the milfnut crawler from a search URL.
    Fetches every video URL from the page and repeats until the limit
    configured in the config file or the last URL present in the DB.
    """
    target_domain = "milfnut"

    # Create a unique job ID
    job_id = str(uuid.uuid4())
    crawler_jobs[job_id] = {
        "status": "pending",
        "target": target_domain,
        "payload": {
            "url": payload.url,
            "max_pages": payload.max_pages,
            "max_urls": payload.max_urls,
        },
        "result": None,
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    # Add to background tasks
    background_tasks.add_task(
        background_crawler_url, job_id, target_domain, payload.url
    )

    return {
        "message": "Milfnut URL crawler started",
        "job_id": job_id,
        "target": target_domain,
        "url": payload.url,
    }


@router.get("/{job_id}", status_code=200)
async def get_crawler_status(job_id: str = Path(..., description="Job ID to check")):
    """Check crawler job status and result (async)."""
    job = crawler_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Invalid job_id")

    result_summary = (
        f"{job['result'].get('total_urls', 0)} URLs extracted."
        if job["result"] and job["result"].get("total_urls")
        else "Result not ready yet."
    )

    return {
        "job_id": job_id,
        "status": job["status"],
        "target": job["target"],
        "started_at": job["started_at"],
        "result": result_summary,
    }
