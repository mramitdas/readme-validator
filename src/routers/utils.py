import asyncio

from src.db.database import AsyncSessionLocal
from src.services.crawler.incestflix import main as incestflix_crawler
from src.services.crud.utils import *
from src.models.incestflix import IncestFlix

crawler_jobs = {}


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
                    # Await the async meta query with explicit db
                    meta = await get_last_meta_record_by_domain(
                        domain=target_domain, db=db
                    )
                    target_url = meta.link if meta else None
                    if not target_url:
                        raise ValueError("No starting URL found for domain")

                loop = asyncio.get_event_loop()
                first_url, filtered_urls, tags = await loop.run_in_executor(
                    None, incestflix_crawler, target_url
                )

                # Await async DB ops with explicit db
                await upsert_meta_record(domain=target_domain, link=first_url, db=db)
                added_count, skipped_count = await insert_data(filtered_urls, model, db=db)

                crawler_jobs[job_id]["status"] = "completed"
                crawler_jobs[job_id]["result"] = {
                    "filtered_urls": filtered_urls,
                    "tags": tags,
                    "total_urls": len(filtered_urls),
                }

                print(
                    f"✅ Crawl completed for {target_url}, {len(filtered_urls)} URLs saved."
                )

        except Exception as e:
            crawler_jobs[job_id]["status"] = "failed"
            crawler_jobs[job_id]["result"] = {"error": str(e)}
            print(f"❌ Crawler failed for job {job_id}: {str(e)}")
