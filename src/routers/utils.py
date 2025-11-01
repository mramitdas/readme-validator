# utils/crawler.py - Refactored async background crawler with shared DB ops

import asyncio
from typing import Any, Dict, Optional, Tuple

from src.db.database import AsyncSessionLocal, get_db  # For manual session
from src.models.incestflix import IncestFlix
from src.models.milfnut import MilfNut

# Imports for scrapers
from src.services.crawler.incestflix import main as incestflix_crawler
from src.services.crawler.milfnut import collect_all_urls  # Milfnut scraper

# Utils for DB
from src.services.crud.utils import (
    get_last_meta_record_by_domain,
    insert_data,
    upsert_meta_record,
)

crawler_jobs = {}


async def shared_db_ops(
    db: get_db,
    target_domain: str,
    first_url: str,
    filtered_urls: list[str],
    tags: list[str],
    model: Any,
) -> Tuple[int, int]:
    """
    Shared DB operations for all crawlers: upsert meta and insert data.
    Returns (added_count, skipped_count) from insert.
    """
    # Upsert meta
    await upsert_meta_record(domain=target_domain, link=first_url, db=db)

    # Insert data
    added_count, skipped_count = await insert_data(filtered_urls, model=model, db=db)

    return added_count, skipped_count


async def background_crawler(
    job_id: str, target_domain: str, target_url: Optional[str] = None
):
    """Run the crawler in background and update job status (async version)."""
    async with AsyncSessionLocal() as db:  # Manual session for background context
        try:
            crawler_jobs[job_id]["status"] = "running"

            if target_domain == "incestflix":
                model = IncestFlix
                if not target_url:
                    meta = await get_last_meta_record_by_domain(
                        domain=target_domain, db=db
                    )
                    target_url = meta.link if meta else None
                    if not target_url:
                        raise ValueError("No starting URL found for domain")

                # Run scraper
                loop = asyncio.get_event_loop()
                first_url, filtered_urls, tags = await loop.run_in_executor(
                    None, incestflix_crawler, target_url
                )

                # Shared DB ops
                added_count, skipped_count = await shared_db_ops(
                    db, target_domain, first_url, filtered_urls, tags, model
                )

                print(
                    f"✅ Incestflix crawl completed for {target_url}, {len(filtered_urls)} URLs saved."
                )

            elif target_domain == "milfnut":
                model = MilfNut
                # Get payload from job
                payload = crawler_jobs[job_id].get("payload", {})
                target = payload.get("target", {})

                if not target:
                    raise ValueError("No target provided for milfnut")

                if not target_url:
                    meta = await get_last_meta_record_by_domain(
                        domain=target_domain, db=db
                    )
                    target_url = meta.link if meta else None

                # Run scraper
                loop = asyncio.get_event_loop()
                unique_urls = await loop.run_in_executor(
                    None,
                    collect_all_urls,
                    target,  # First arg
                    20,  # max_pages
                    10,  # max_workers
                )

                # Derive values for shared ops
                first_url = (
                    unique_urls[0]
                    if unique_urls
                    else (list(target.values())[0] if target else None)
                )
                tags = list(target.keys())
                filtered_urls = unique_urls

                # Shared DB ops
                added_count, skipped_count = await shared_db_ops(
                    db, target_domain, first_url, filtered_urls, tags, model
                )

                print(f"✅ Milfnut crawl completed, {len(filtered_urls)} URLs saved.")

            else:
                raise ValueError(f"Unsupported domain: {target_domain}")

            # Common completion update
            crawler_jobs[job_id]["status"] = "completed"
            crawler_jobs[job_id]["result"] = {
                "filtered_urls": filtered_urls,
                "tags": tags,
                "total_urls": len(filtered_urls),
            }

        except Exception as e:
            crawler_jobs[job_id]["status"] = "failed"
            crawler_jobs[job_id]["result"] = {"error": str(e)}
            print(f"❌ Crawler failed for job {job_id}: {str(e)}")
