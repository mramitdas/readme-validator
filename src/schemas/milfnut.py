from typing import Dict

from pydantic import BaseModel, Field


class MilfNutCrawlerPayload(BaseModel):
    target: Dict[str, str] = Field(
        ...,
        description="Dict of keyword: target_url (e.g., {'mom': 'https://milfnut.com/mom123'})",
    )
