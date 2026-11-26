# utils/meta.py - Async utility for Meta model queries

from math import ceil
from typing import List, Optional, Tuple

from fastapi import Depends
from sqlalchemy import select, func, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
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
    domain: str,
    link: str,
    host_url: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Atomically insert or update a Meta record by domain (unique key).
    Concurrent upserts for the same domain cannot race on the constraint.
    """
    stmt = (
        sqlite_insert(Meta)
        .values(domain=domain, link=link, host_url=host_url)
        .on_conflict_do_update(
            index_elements=[Meta.domain],
            set_={
                "link": link,
                "host_url": host_url,
                "updated_at": func.now(),
            },
        )
        .returning(Meta.id, Meta.domain, Meta.link)
    )
    meta = (await db.execute(stmt)).scalar_one_or_none()
    await db.commit()
    return meta


async def insert_data(
    urls: List[str],
    model: type[VideoLinkBase],  # Required: e.g., MilfNut
    status: Optional[StatusEnum] = StatusEnum.Pending,
    db: AsyncSession = Depends(get_db),
) -> Tuple[int, int, List[str]]:
    """
    Bulk insert new video URLs into the specified model/table, skipping duplicates.
    Always returns (added_count, skipped_count, added_urls) for DB duplicates.
    """
    # Dedupe within the batch, preserving order
    urls = list(dict.fromkeys(urls))
    if not urls:
        print("⚠️ No URLs provided to insert.")
        return 0, 0, []

    # Step 1: Fetch existing URLs to avoid duplicates
    result = await db.execute(select(model.link).where(model.link.in_(urls)))
    existing_set = set(result.scalars().all())

    # Step 2: Filter new URLs (in-batch duplicates already removed above)
    new_urls = [url for url in urls if url not in existing_set]

    # Step 3: Bulk insert new ones; on_conflict_do_nothing makes it race-safe
    added_urls: List[str] = []
    if new_urls:
        stmt = (
            sqlite_insert(model)
            .values([{"link": url, "status": status} for url in new_urls])
            .on_conflict_do_nothing(index_elements=[model.link])
            .returning(model.link)
        )
        added_urls = list((await db.execute(stmt)).scalars().all())
        await db.commit()

    added_count = len(added_urls)
    skipped_count = len(urls) - len(added_urls)

    print(
        f"✅ Inserted {added_count} new URLs into {model.__tablename__} (skipped {skipped_count} duplicates)."
    )
    return added_count, skipped_count, added_urls


async def db_add_to_queue(
    urls: List[str],
    model: type[VideoLinkBase],
    db: AsyncSession,
    site_token: str = "milfnut",
) -> Tuple[List[dict], List[str]]:
    """
    Dedupe URLs against DB, insert new ones with Pending status, and enqueue them
    for download. Returns (queue_items, duplicate_urls).
    """
    from src.services.downloader.core import add_to_queue

    if not urls:
        return [], []

    _added, _skipped, added_urls = await insert_data(
        urls, model=model, status=StatusEnum.Pending, db=db
    )
    added_set = set(added_urls)
    duplicates = [url for url in urls if url not in added_set]
    items = [add_to_queue(url, site_token=site_token) for url in added_urls]
    return items, duplicates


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


async def fetch_pending_links(
    model: type[VideoLinkBase],
    db: AsyncSession = Depends(get_db),
) -> List[str]:
    """
    Return every link in the model whose status is still Pending.
    Used at startup to re-enqueue URLs that were never downloaded.
    """
    result = await db.execute(
        select(model.link).where(model.status == StatusEnum.Pending)
    )
    return list(result.scalars().all())


async def update_statuses(
    model: type[VideoLinkBase],
    updates: List[Tuple[str, StatusEnum]],
    db: AsyncSession = Depends(get_db),
) -> int:
    """
    Persist terminal download statuses (Done/Failed) to the model table, keyed
    by link. Uses a plain UPDATE so links without a matching DB row are a no-op
    (never inserts new rows). Returns the number of update statements run.
    """
    if not updates:
        return 0

    for link, status in updates:
        await db.execute(
            update(model)
            .where(model.link == link)
            .values(status=status, updated_at=func.now())
        )
    await db.commit()
    return len(updates)
