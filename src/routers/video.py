# routers/video.py - Updated /add route with Pydantic V2 schema integration

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db
from src.models.incestflix import IncestFlix
from src.models.milfnut import MilfNut
from src.schemas.video import AddUrlsPayload, AddUrlsResponse
from src.services.crud.utils import insert_data

router = APIRouter(prefix="/video", tags=["video"])


@router.post("/add", response_model=AddUrlsResponse, status_code=201)
async def add_urls(
    payload: AddUrlsPayload,
    db: AsyncSession = Depends(get_db),
):
    """
    Add URLs to a specified table (incestflix or milfnut).
    Input duplicates are automatically deduplicated; DB duplicates are skipped and reported.
    """
    # Parse and dedup newline-separated URLs
    all_lines: List[str] = [line.strip() for line in payload.urls if line.strip()]
    urls: List[str] = list(set(all_lines))  # Ensure unique

    if not urls:
        raise HTTPException(status_code=400, detail="No valid URLs after parsing")

    # Map table_name to model
    model_map = {"incestflix": IncestFlix, "milfnut": MilfNut}
    model = model_map[payload.table_name]

    # Insert (returns added/skipped for DB dups)
    added_count, skipped_count = await insert_data(urls, model=model, db=db)

    input_deduplicated = len(all_lines) - len(urls)  # Count of input dups
    message = f"Successfully added {added_count} new URL{'s' if added_count != 1 else ''} to the {payload.table_name.value} table."

    return AddUrlsResponse(
        message=message,
        table_name=payload.table_name,
        added_count=added_count,
        skipped_count=skipped_count,
        input_deduplicated=input_deduplicated,
    )
