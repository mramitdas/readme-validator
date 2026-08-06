# src/routers/config.py - FastAPI router for runtime configuration

from typing import Any, Dict

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db
from src.services.settings import effective_settings, update_settings

router = APIRouter(prefix="/config", tags=["config"])


class ConfigItem(BaseModel):
    key: str
    value: str
    type: str
    requires_restart: bool
    label: str


class ConfigResponse(BaseModel):
    settings: list[ConfigItem]


class ConfigUpdatePayload(BaseModel):
    settings: Dict[str, Any]


@router.get("", response_model=ConfigResponse, status_code=200)
async def get_config(db: AsyncSession = Depends(get_db)):
    """Get all effective settings."""
    items = await effective_settings(db)
    return ConfigResponse(
        settings=[ConfigItem(**item) for item in items]
    )


@router.put("", response_model=ConfigResponse, status_code=200)
async def update_config(
    payload: ConfigUpdatePayload, db: AsyncSession = Depends(get_db)
):
    """Validate and persist setting overrides, applied live."""
    items = await update_settings(db, payload.settings)
    return ConfigResponse(
        settings=[ConfigItem(**item) for item in items]
    )