# utils/crawler.py - Refactored async background crawler with shared DB ops

import asyncio
from typing import Any, Optional, Tuple

from src.db.database import AsyncSessionLocal, get_db  # For manual session
from src.models.milfnut import MilfNut

# Imports for scrapers
from src.services.crawler.milfnut import (
    collect_all_urls,
    crawl_search_url,
)  # Milfnut scraper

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

            if target_domain == "milfnut":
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


async def background_crawler_url(
    job_id: str, target_domain: str, search_url: str
):
    """
    Run the URL-based crawler in background.
    Fetches every video URL from the search page and repeats until
    the limit configured in the config file or the last URL in the DB.
    """
    async with AsyncSessionLocal() as db:
        try:
            crawler_jobs[job_id]["status"] = "running"

            if target_domain == "milfnut":
                model = MilfNut
                payload = crawler_jobs[job_id].get("payload", {})
                max_pages = payload.get("max_pages")
                max_urls = payload.get("max_urls")

                # Get the last URL from DB to know where to stop
                meta = await get_last_meta_record_by_domain(
                    domain=target_domain, db=db
                )
                last_url = meta.link if meta else None

                # Run the URL crawler
                loop = asyncio.get_event_loop()
                unique_urls = await loop.run_in_executor(
                    None,
                    crawl_search_url,
                    search_url,
                    max_pages if max_pages else 10,
                    max_urls if max_urls else 100,
                    last_url,
                )

                # Derive values for shared ops
                first_url = unique_urls[0] if unique_urls else search_url
                tags = [search_url]
                filtered_urls = unique_urls

                # Shared DB ops
                added_count, skipped_count = await shared_db_ops(
                    db, target_domain, first_url, filtered_urls, tags, model
                )

                print(f"✅ Milfnut URL crawl completed, {len(filtered_urls)} URLs saved.")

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
