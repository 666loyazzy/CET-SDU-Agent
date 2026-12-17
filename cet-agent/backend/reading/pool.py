"""Background candidate pool for validated AI reading exercises.

Each exact ``(level, exercise_type, topic)`` combination holds at most one
hidden candidate. A request claims that row instantly and queues one serial
replacement, keeping model traffic bounded while preserving the selected
topic.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import ReadingExercise, ReadingGenerationPool, ReadingQuestion
from backend.db.session import async_session_factory
from backend.generation_guard import generation_enabled, record_failure
from backend.reading.schemas import GenerateReadingRequest
from backend.reading.service import create_generated_exercise

log = logging.getLogger("cet-agent.reading.pool")

ANY_TOPIC = "__any__"


@dataclass(frozen=True)
class PoolKey:
    level: str
    exercise_type: str
    topic_hint: str | None


_queue: asyncio.Queue[PoolKey] | None = None
_worker: asyncio.Task[None] | None = None
_queued: set[PoolKey] = set()


def topic_key(topic_hint: str | None) -> str:
    value = (topic_hint or "").strip()
    return value or ANY_TOPIC


async def _questions(
    session: AsyncSession, exercise_id: int
) -> list[ReadingQuestion]:
    return list(
        (
            await session.scalars(
                select(ReadingQuestion)
                .where(ReadingQuestion.exercise_id == exercise_id)
                .order_by(ReadingQuestion.q_no)
            )
        ).all()
    )


def _current_candidate_shape(
    exercise: ReadingExercise, questions: list[ReadingQuestion]
) -> bool:
    """Reject pre-change two-passage careful candidates without deleting data."""
    if exercise.exercise_type != "careful_reading":
        return True
    try:
        passages = json.loads(exercise.content_json).get("passages") or []
    except (TypeError, ValueError, AttributeError):
        return False
    return (
        len(passages) == 1
        and len(questions) == 5
        and [question.q_no for question in questions] == list(range(46, 51))
        and all(question.passage_index == 1 for question in questions)
    )


async def claim_candidate(
    session: AsyncSession,
    *,
    level: str,
    exercise_type: str,
    topic_hint: str | None,
) -> tuple[ReadingExercise, list[ReadingQuestion]] | None:
    """Reveal and return the ready candidate for an exact pool key."""
    row = await session.scalar(
        select(ReadingGenerationPool).where(
            ReadingGenerationPool.level == level,
            ReadingGenerationPool.exercise_type == exercise_type,
            ReadingGenerationPool.topic_key == topic_key(topic_hint),
            ReadingGenerationPool.status == "ready",
        )
    )
    if row is None or row.exercise_id is None:
        return None

    exercise = await session.get(ReadingExercise, row.exercise_id)
    if exercise is None or not exercise.pool_hidden:
        row.status = "empty"
        row.exercise_id = None
        row.last_error = "candidate exercise missing or already visible"
        await session.commit()
        return None

    questions = await _questions(session, exercise.id)
    if not _current_candidate_shape(exercise, questions):
        row.status = "empty"
        row.exercise_id = None
        row.last_error = "candidate uses obsolete reading shape"
        await session.commit()
        return None

    row.status = "empty"
    row.exercise_id = None
    row.last_error = None
    exercise.pool_hidden = False
    exercise.created_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(exercise)
    log.info(
        "reading candidate claimed: %s/%s/%s -> exercise %d",
        level,
        exercise_type,
        topic_key(topic_hint),
        exercise.id,
    )
    return exercise, questions


async def refill_candidate(key: PoolKey) -> None:
    """Ensure exactly one hidden, fully validated candidate is ready."""
    if not generation_enabled():
        return
    async with async_session_factory() as session:
        key_topic = topic_key(key.topic_hint)
        row = await session.scalar(
            select(ReadingGenerationPool).where(
                ReadingGenerationPool.level == key.level,
                ReadingGenerationPool.exercise_type == key.exercise_type,
                ReadingGenerationPool.topic_key == key_topic,
            )
        )
        if row is not None and row.status == "ready" and row.exercise_id is not None:
            exercise = await session.get(ReadingExercise, row.exercise_id)
            if exercise is not None and exercise.pool_hidden:
                questions = await _questions(session, exercise.id)
                if _current_candidate_shape(exercise, questions):
                    return

        if row is None:
            row = ReadingGenerationPool(
                level=key.level,
                exercise_type=key.exercise_type,
                topic_key=key_topic,
                status="building",
            )
            session.add(row)
        else:
            row.status = "building"
            row.exercise_id = None
            row.last_error = None
        await session.commit()

        try:
            exercise = await create_generated_exercise(
                session,
                GenerateReadingRequest(
                    level=key.level,
                    exercise_type=key.exercise_type,
                    topic_hint=key.topic_hint,
                ),
                pool_hidden=True,
            )
        except Exception as exc:
            problem = record_failure(exc)
            await session.rollback()
            row = await session.scalar(
                select(ReadingGenerationPool).where(
                    ReadingGenerationPool.level == key.level,
                    ReadingGenerationPool.exercise_type == key.exercise_type,
                    ReadingGenerationPool.topic_key == key_topic,
                )
            )
            if row is not None:
                row.status = "failed"
                row.exercise_id = None
                row.last_error = problem.detail
                await session.commit()
            log.warning(
                "reading candidate refill failed for %s/%s/%s: %s",
                key.level,
                key.exercise_type,
                key_topic,
                problem.detail,
            )
            return

        row = await session.scalar(
            select(ReadingGenerationPool).where(
                ReadingGenerationPool.level == key.level,
                ReadingGenerationPool.exercise_type == key.exercise_type,
                ReadingGenerationPool.topic_key == key_topic,
            )
        )
        if row is None:
            row = ReadingGenerationPool(
                level=key.level,
                exercise_type=key.exercise_type,
                topic_key=key_topic,
            )
            session.add(row)
        row.status = "ready"
        row.exercise_id = exercise.id
        row.last_error = None
        await session.commit()
        log.info(
            "reading candidate ready: %s/%s/%s -> exercise %d",
            key.level,
            key.exercise_type,
            key_topic,
            exercise.id,
        )


async def _worker_loop() -> None:
    assert _queue is not None
    while True:
        key = await _queue.get()
        try:
            await refill_candidate(key)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("unexpected reading-pool worker error for %s", key)
        finally:
            _queued.discard(key)
            _queue.task_done()


def _ensure_worker() -> None:
    global _queue, _worker
    loop = asyncio.get_running_loop()
    if _queue is None:
        _queue = asyncio.Queue()
    if _worker is None or _worker.done():
        _worker = loop.create_task(_worker_loop(), name="reading-candidate-pool")


def schedule_refill(
    *,
    level: str,
    exercise_type: str,
    topic_hint: str | None,
    warm_all_topics: bool = False,
) -> None:
    """Queue only this key; retain the legacy keyword without bulk warming."""
    if not generation_enabled():
        return
    _ensure_worker()
    assert _queue is not None
    keys = [PoolKey(level, exercise_type, (topic_hint or "").strip() or None)]

    for key in keys:
        if key in _queued:
            continue
        _queued.add(key)
        _queue.put_nowait(key)


def warm_all_candidates() -> None:
    """Compatibility entry point: startup never creates paid generation work."""


async def stop_worker() -> None:
    """Cancel the background worker during FastAPI shutdown/reload."""
    global _queue, _worker
    if _worker is not None and not _worker.done():
        _worker.cancel()
        try:
            await _worker
        except asyncio.CancelledError:
            pass
    _worker = None
    _queue = None
    _queued.clear()


async def pool_status(
    session: AsyncSession,
    *,
    level: str | None = None,
    exercise_type: str | None = None,
) -> list[dict[str, Any]]:
    stmt = select(ReadingGenerationPool).order_by(
        ReadingGenerationPool.level,
        ReadingGenerationPool.exercise_type,
        ReadingGenerationPool.topic_key,
    )
    if level:
        stmt = stmt.where(ReadingGenerationPool.level == level)
    if exercise_type:
        stmt = stmt.where(ReadingGenerationPool.exercise_type == exercise_type)
    rows = list((await session.scalars(stmt)).all())
    return [
        {
            "level": row.level,
            "exercise_type": row.exercise_type,
            "topic_hint": None if row.topic_key == ANY_TOPIC else row.topic_key,
            "status": row.status,
            "has_candidate": row.status == "ready" and row.exercise_id is not None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
        for row in rows
    ]
