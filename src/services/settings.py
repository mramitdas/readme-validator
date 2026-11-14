# src/services/settings.py - Persistence + wiring for runtime settings

from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import SETTINGS, apply_settings, reset_setting, validate_setting
from src.models.setting import AppSetting


async def load_all(session: AsyncSession) -> Dict[str, str]:
    """Read all persisted settings from the DB."""
    result = await session.execute(select(AppSetting))
    rows = result.scalars().all()
    return {row.key: row.value for row in rows}


async def load_into_memory(session: AsyncSession) -> None:
    """Apply persisted overrides into the in-memory runtime store."""
    persisted = await load_all(session)
    apply_settings(persisted)


async def update_settings(
    session: AsyncSession, updates: Dict[str, str]
) -> List[dict]:
    """
    Validate and persist setting overrides, then apply them live.

    Returns the list of updated settings (effective values + metadata).
    Unknown keys or invalid values are skipped.
    """
    applied: Dict[str, str] = {}
    for key, value in updates.items():
        if key not in SETTINGS:
            continue
        coerced = str(value)
        if not validate_setting(key, coerced):
            continue
        # Atomic upsert: insert or update in a single statement so
        # concurrent PUTs can't hit the unique constraint.
        stmt = (
            sqlite_insert(AppSetting)
            .values(key=key, value=coerced)
            .on_conflict_do_update(
                index_elements=[AppSetting.key],
                set_={"value": coerced},
            )
        )
        await session.execute(stmt)
        applied[key] = coerced

    await session.commit()

    if applied:
        apply_settings(applied)

    # Re-read effective settings for the response
    from src.core.config import get_all_settings

    return get_all_settings()


async def reset_setting_value(session: AsyncSession, key: str) -> bool:
    """Remove a persisted override for a setting; false if it wasn't set."""
    if key not in SETTINGS:
        return False
    result = await session.execute(
        select(AppSetting).where(AppSetting.key == key)
    )
    row = result.scalar_one_or_none()
    if row is None:
        return False
    await session.delete(row)
    await session.commit()
    reset_setting(key)
    return True


async def effective_settings(session: AsyncSession) -> List[dict]:
    """Return effective settings (DB overrides applied on top of defaults)."""
    from src.core.config import get_all_settings

    await load_into_memory(session)
    return get_all_settings()