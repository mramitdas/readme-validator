# utils/meta.py - Async utility for Meta model queries

from typing import List, Optional

from fastapi import Depends
from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Integer,
    String,
    create_engine,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db
from src.models.base import StatusEnum
from src.models.incestflix import IncestFlix
from src.models.utils import Meta


async def get_last_meta_record_by_domain(
    domain: str, db: AsyncSession = Depends(get_db)
):
    """
    Return the most recently created or updated record for a given domain.
    """
    result = await db.execute(
        select(Meta).filter(Meta.domain == domain).order_by(Meta.updated_at.desc())
    )
    return result.scalar_one_or_none()


async def upsert_meta_record(
    domain: str, link: str, db: AsyncSession = Depends(get_db)
):
    """
    Update existing Meta record by domain, or create it if it doesn't exist.
    """
    # Try to find an existing record
    result = await db.execute(select(Meta).filter(Meta.domain == domain))
    meta = result.scalar_one_or_none()

    if meta:
        # Update existing record (updated_at auto-handled by model)
        meta.link = link
        print(f"🔄 Updated existing record for domain: {domain}")
    else:
        # Create new record (created_at/updated_at auto-handled by model)
        meta = Meta(domain=domain, link=link)
        db.add(meta)
        print(f"🆕 Created new record for domain: {domain}")

    await db.commit()
    await db.refresh(meta)
    return meta


async def insert_data(
    urls: List[str],
    status: Optional[StatusEnum] = StatusEnum.Pending,
    db: AsyncSession = Depends(get_db),
):
    """
    Bulk insert new video URLs into the database, skipping duplicates.
    Assumes IncestFlix table; adjust model for other sites.
    """
    if not urls:
        print("⚠️ No URLs provided to insert.")
        return

    # Step 1: Fetch existing URLs to avoid duplicates
    result = await db.execute(select(IncestFlix.link).where(IncestFlix.link.in_(urls)))
    existing = result.scalars().all()
    existing_set = set(existing)

    # Step 2: Filter new URLs
    new_urls = [url for url in urls if url not in existing_set]
    if not new_urls:
        print("✅ All URLs already exist in DB.")
        return

    # Step 3: Bulk insert new ones
    stmt = pg_insert(IncestFlix).values(
        [{"link": url, "status": status} for url in new_urls]
    )
    await db.execute(stmt)
    await db.commit()

    print(
        f"✅ Inserted {len(new_urls)} new URLs (skipped {len(existing_set)} duplicates)."
    )
