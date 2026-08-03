from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Path
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db
from src.services.crud.utils import fetch_links_from_db
from src.services.downloader.core import download_queue, download_status

router = APIRouter(prefix="/downloader", tags=["downloader"])


@router.post("/start", status_code=202)
async def start_downloads(
    background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)
):
    """
    Start downloads for all Pending URLs in DB.
    Queues them for the multiprocessing worker.
    """
    records = await fetch_links_from_db(db)
    if not records:
        raise HTTPException(
            status_code=404, detail="No URLs to download! (No Pending records)"
        )

    # Queue all records (process-safe)
    for record in records:
        download_queue.put(record)

    return {
        "message": f"Downloads queued for {len(records)} URLs!",
        "queued_count": len(records),
    }


@router.get("/status/{video_id}", status_code=200)
async def get_download_status(
    video_id: int = Path(..., description="Video ID to check")
):
    """Check download status for a video."""
    status = dict(download_status.get(video_id, {}))  # Copy to dict for JSON
    if not status:
        raise HTTPException(status_code=404, detail="Video ID not found")
    return status
