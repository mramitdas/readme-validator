# schemas/video.py - Pydantic schemas for video URL payloads and responses (V2 compatible)

from pydantic import BaseModel, Field, field_validator
from typing import List
from enum import Enum


class TableNameEnum(str, Enum):
    incestflix = "incestflix"
    milfnut = "milfnut"


class AddUrlsPayload(BaseModel):
    table_name: TableNameEnum = Field(
        ..., description="Target table: 'incestflix' or 'milfnut'"
    )
    urls: List[str] = Field(
        ...,
        description="List of URLs to add (e.g., ['https://url1.com', 'https://url2.com'])",
    )

    @field_validator("urls")
    @classmethod
    def validate_urls(cls, v: List[str]) -> List[str]:
        if not v:
            raise ValueError("URLs list cannot be empty")
        # Strip whitespace and dedup input (no error for duplicates; just unique them)
        cleaned_urls = [url.strip() for url in v if url.strip()]
        unique_urls = list(set(cleaned_urls))  # Dedup input
        if len(cleaned_urls) > 10000:  # Limit on input URLs (before dedup)
            raise ValueError("Too many URLs (max 10000)")
        # Optional: Log dedup count if needed, but no error
        if len(unique_urls) < len(cleaned_urls):
            print(
                f"📝 Deduplicated {len(cleaned_urls) - len(unique_urls)} duplicates from input; processing {len(unique_urls)} unique URLs."
            )
        return unique_urls  # Return deduplicated list for route use


# Response schema (includes counts for transparency)
class AddUrlsResponse(BaseModel):
    message: str = Field(..., description="Summary of the operation")
    table_name: str = Field(..., description="The target table")
    added_count: int = Field(..., description="Number of new URLs added to DB")
    skipped_count: int = Field(
        0, description="Number of URLs skipped (already exist in DB)"
    )
    input_deduplicated: int = Field(
        0, description="Number of duplicates removed from input payload"
    )
