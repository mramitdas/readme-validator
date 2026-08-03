from typing import Dict, Optional

from pydantic import BaseModel, Field


class MilfNutCrawlerPayload(BaseModel):
    target: Dict[str, str] = Field(
        ...,
        description="Dict of keyword: target_url (e.g., {'mom': 'https://milfnut.com/mom123'})",
    )


class MilfNutCrawlerUrlPayload(BaseModel):
    url: str = Field(
        ...,
        description="Search URL to crawl (e.g., https://milfnut.com/?s=mom)",
    )
    max_pages: Optional[int] = Field(
        None, description="Maximum number of pages to crawl (defaults to config)"
    )
    max_urls: Optional[int] = Field(
        None, description="Maximum number of URLs to collect (defaults to config)"
    )
