# utils/meta.py - Async utility for Meta model queries

from math import ceil
from typing import List, Optional, Tuple

from fastapi import Depends
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db
from src.models.base import StatusEnum, VideoLinkBase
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
    model: type[VideoLinkBase],  # Required: e.g., MilfNut
    status: Optional[StatusEnum] = StatusEnum.Pending,
    db: AsyncSession = Depends(get_db),
) -> Tuple[int, int]:
    """
    Bulk insert new video URLs into the specified model/table, skipping duplicates.
    Always returns (added_count, skipped_count) for DB duplicates.
    """
    if not urls:
        print("⚠️ No URLs provided to insert.")
        return 0, 0

    # Step 1: Fetch existing URLs to avoid duplicates
    result = await db.execute(select(model.link).where(model.link.in_(urls)))
    existing = result.scalars().all()
    existing_set = set(existing)
    skipped_count = len(existing_set)

    # Step 2: Filter new URLs
    new_urls = [url for url in urls if url not in existing_set]
    added_count = len(new_urls)
    if not new_urls:
        print("✅ All URLs already exist in DB.")
        return added_count, skipped_count

    # Step 3: Bulk insert new ones
    stmt = pg_insert(model).values(
        [{"link": url, "status": status} for url in new_urls]
    )
    await db.execute(stmt)
    await db.commit()

    print(
        f"✅ Inserted {added_count} new URLs into {model.__tablename__} (skipped {skipped_count} duplicates)."
    )
    return added_count, skipped_count


async def fetch_links_from_db(
    model: type[VideoLinkBase],
    page: int = 1,
    limit: int = 50,
    db: AsyncSession = None,
):
    """
    Generic async pagination: works for any model that inherits from VideoLinkBase.
    """
    # ✅ Count
    total_stmt = (
        select(func.count())
        .select_from(model)
        .where(model.status == StatusEnum.Pending)
    )
    total_count = (await db.execute(total_stmt)).scalar()
    total_pages = ceil(total_count / limit) if total_count else 1

    offset = (page - 1) * limit

    # ✅ Select id and link columns from the model
    stmt = (
        select(model.id, model.link)
        .where(model.status == StatusEnum.Pending)
        .order_by(model.id)
        .offset(offset)
        .limit(limit)
    )

    result = (await db.execute(stmt)).all()

    print(f"📥 Fetched {len(result)} links (Page {page}/{total_pages})")

    return result, total_pages
