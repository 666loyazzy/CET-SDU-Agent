"""Cross-module practice session log.

One row per completed listening, speaking, reading or writing practice. Vocab activity is per-attempt so it lives on `review_events`
instead — different granularity, different table.

Log fires are best-effort: caller wraps in try/except so a session insert
failure never blocks the primary flow (finishing an essay, ending a chat).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import PracticeSession, ReadingExercise

DEFAULT_USER_ID = 1


async def log_session(
    session: AsyncSession,
    module: str,
    score: float | None = None,
    started_at: datetime | None = None,
    ended_at: datetime | None = None,
    meta: dict[str, Any] | None = None,
    user_id: int = DEFAULT_USER_ID,
) -> PracticeSession:
    """Insert one PracticeSession row. Meta is JSON-serialised to text."""
    now = datetime.now(UTC)
    row = PracticeSession(
        user_id=user_id,
        module=module,
        started_at=started_at or now,
        ended_at=ended_at or now,
        score=score,
        meta_json=json.dumps(meta, ensure_ascii=False) if meta else None,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def recent_sessions(
    session: AsyncSession,
    module: str | None = None,
    limit: int = 20,
    user_id: int = DEFAULT_USER_ID,
    level: str | None = None,
) -> list[dict[str, Any]]:
    limit = max(1, min(limit, 100))
    stmt = (
        select(PracticeSession)
        .where(PracticeSession.user_id == user_id)
        .order_by(PracticeSession.ended_at.desc(), PracticeSession.id.desc())
    )
    if module:
        stmt = stmt.where(PracticeSession.module == module)
    if level:
        # Older reading attempts only stored exercise_id. Resolve these before
        # limiting so a run of CET-4 attempts cannot hide the last CET-6 ones.
        raw = PracticeSession.meta_json
        meta_json = case((func.json_valid(raw), raw), else_="{}")
        stored = func.json_extract(meta_json, "$.level")
        exercise_level = (
            select(ReadingExercise.level)
            .where(ReadingExercise.id == func.json_extract(meta_json, "$.exercise_id"))
            .scalar_subquery()
        )
        resolved = func.coalesce(stored, case((PracticeSession.module == "reading", exercise_level)))
        stmt = stmt.where(func.lower(func.replace(resolved, "-", "")) == level)
    rows = (await session.execute(stmt.limit(limit))).scalars().all()
    out: list[dict[str, Any]] = []
    for r in rows:
        meta: dict[str, Any] | None = None
        if r.meta_json:
            try:
                meta = json.loads(r.meta_json)
            except json.JSONDecodeError:
                meta = None
        if level and r.module == "reading" and isinstance(meta, dict):
            meta.setdefault("level", level)
        out.append({
            "id": r.id,
            "module": r.module,
            "score": r.score,
            "started_at": r.started_at.isoformat() if r.started_at else None,
            "ended_at": r.ended_at.isoformat() if r.ended_at else None,
            "meta": meta,
        })
    return out
