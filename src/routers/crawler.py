# routers/crawler.py - FastAPI router for domain crawler endpoints

import threading
import time
import uuid
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Path, Query
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/crawler", tags=["crawler"])

# Assume background_crawler is defined in a utils/crawler.py or similar
from .utils import background_crawler, crawler_jobs  # Import your background function


@router.post("/", status_code=202)
async def domain_crawler(
    background_tasks: BackgroundTasks,
    target_domain: str = Query(..., description="Target domain to crawl"),
    target_url: Optional[str] = Query(None, description="Optional starting URL"),
):
    """Start the crawler in the background."""
    if not target_domain:
        raise HTTPException(status_code=400, detail="Target domain required")

    # Create a unique job ID
    job_id = str(uuid.uuid4())
    crawler_jobs[job_id] = {
        "status": "pending",
        "target": target_domain,
        "result": None,
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    # Add to background tasks (runs after response)
    background_tasks.add_task(background_crawler, job_id, target_domain, target_url)

    return {"message": "Crawler started", "job_id": job_id, "target": target_domain}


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
