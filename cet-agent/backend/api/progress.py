"""Cross-module practice history and score estimates."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.pronunciation import owner
from backend.db.session import get_session
from backend.progress import log_session, recent_sessions
from backend.progress.score_prediction import Level, ScorePrediction, predict_score
from backend.progress.exam_letter import exam_letter

router = APIRouter(prefix="/progress", tags=["progress"])

DEFAULT_USER_ID = 1


class SessionLogRequest(BaseModel):
    module: Literal["listening", "speaking", "writing"]
    score: float | None = Field(default=None, ge=0.0, le=100.0)
    meta: dict[str, Any] | None = None
    user_id: int = Field(default=DEFAULT_USER_ID)


class ScorePredictionRequest(BaseModel):
    level: Level
    wordbook_study: dict[int, AwareDatetime] = Field(default_factory=dict, max_length=20000)


@router.post("/score-prediction")
async def get_score_prediction(
    request: ScorePredictionRequest,
    session: AsyncSession = Depends(get_session),
    user: str = Depends(owner),
) -> ScorePrediction:
    return await predict_score(
        session, level=request.level, user_id=DEFAULT_USER_ID, wordbook_study=request.wordbook_study,
        owner_id=user,
    )


@router.get("/exam-letter")
async def get_exam_letter(
    level: Literal["CET-4", "CET-6"],
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    return await exam_letter(session, level, DEFAULT_USER_ID)


@router.get("/sessions")
async def get_sessions(
    module: str | None = None,
    limit: int = 20,
    level: Literal["cet4", "cet6"] | None = None,
    user_id: int = DEFAULT_USER_ID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    rows = await recent_sessions(session, module=module, limit=limit, user_id=user_id, level=level)
    return {"count": len(rows), "sessions": rows}


@router.post("/log")
async def post_session_log(
    req: SessionLogRequest,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    row = await log_session(
        session,
        module=req.module,
        score=req.score,
        meta=req.meta,
        user_id=req.user_id,
    )
    return {"id": row.id, "module": row.module, "ended_at": row.ended_at.isoformat()}
