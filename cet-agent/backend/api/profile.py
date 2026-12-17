"""Local single-user profile. Derived observations do not modify source records."""
import json
from datetime import UTC, date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.pronunciation import owner
from backend.db.models import LearnerProfileSettings
from backend.db.session import get_session
from backend.profile import build_profile
from backend.progress.insights import build_metrics
from backend.progress.trail import events, all_facts

router = APIRouter(prefix="/profile", tags=["profile"])


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    target_level: Literal["cet4", "cet6"] = "cet4"
    exam_date: date | None = None
    daily_minutes: int = Field(default=30, ge=5, le=240)
    feedback_style: Literal["concise", "detailed"] = "detailed"
    interests: str = Field(default="", max_length=300)
    target_score: int | None = Field(default=None, ge=1, le=710)
    focus: list[Literal["vocab", "reading", "listening", "speaking", "pronunciation",
                        "writing", "exam", "translation"]] = Field(default_factory=list, max_length=8)
    personalized: bool = True
    tracking: bool = True
    ai_memory: bool = False


class SettingsUpdate(Settings):
    version: int = Field(ge=0)


def public_settings(row):
    return {"settings": Settings.model_validate_json(row.settings_json).model_dump(mode="json") if row else Settings().model_dump(mode="json"),
            "version": row.version if row else 0,
            "updated_at": row.updated_at if row else None,
            "source": "user" if row else "default"}


@router.get("/settings")
async def get_settings(session: AsyncSession = Depends(get_session)):
    return public_settings(await session.get(LearnerProfileSettings, 1))


@router.put("/settings")
async def save_settings(request: SettingsUpdate, session: AsyncSession = Depends(get_session)):
    data = request.model_dump(mode="json", exclude={"version"})
    encoded = json.dumps(data, ensure_ascii=False)
    try:
        if request.version == 0:
            session.add(LearnerProfileSettings(user_id=1, settings_json=encoded, version=1))
            await session.flush()
        else:
            result = await session.execute(update(LearnerProfileSettings).where(
                LearnerProfileSettings.user_id == 1,
                LearnerProfileSettings.version == request.version,
            ).values(settings_json=encoded, version=request.version + 1, updated_at=datetime.now(UTC)))
            if result.rowcount != 1:
                raise HTTPException(409, "设置已在其他页面更新，请重新加载后再保存。")
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(409, "设置已在其他页面更新，请重新加载后再保存。") from None
    return public_settings(await session.get(LearnerProfileSettings, 1))


@router.get("")
async def profile(
    level: Literal["cet4", "cet6"] = "cet4",
    days: int = Query(90, ge=7, le=365),
    session: AsyncSession = Depends(get_session),
    user: str = Depends(owner),
):
    now = datetime.now(UTC)
    legacy = await build_profile(session, level, days, now=now, owner_id=user)
    rows = await events(session, user, level, days * 2, now)
    warnings = []
    facts = await all_facts(session, user, level, days * 2, now, rows, warnings)
    metrics, _ = build_metrics(facts, days, now)
    return {**legacy, "metrics": metrics, "warnings": warnings}
