"""Background pool of complete timed CET papers.

One fully materialized paper per level is kept ready.  A learner only claims a
finished paper; generation and TTS never run inside the learner's request.
After a claim, the serial worker quietly prepares the replacement.
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend import generation_guard
from backend.db.models import TimedExamSession
from backend.db.session import async_session_factory
from backend.timed_exam.service import prepare_exam

log = logging.getLogger("cet-agent.timed-exam.pool")

LEVELS = ("cet4", "cet6")
_queue: asyncio.Queue[str] | None = None
_worker: asyncio.Task[None] | None = None
_queued: set[str] = set()
# Polling may initiate one attempt per level in this service lifetime. A new
# deployment can retry old failures; further attempts require an explicit POST.
_auto_requested: set[str] = set()


def audio_available() -> bool:
    """The speech service may provide real audio without a separate API key."""
    from backend.speech_synthesis import tts_available

    return tts_available()


def generation_enabled() -> bool:
    """A ready paper needs the primary text service and a working audio path."""
    return generation_guard.generation_enabled() and audio_available()


async def claim_candidate(
    session: AsyncSession, *, level: str
) -> TimedExamSession | None:
    """Atomically turn one hidden ready candidate into a learner exam."""
    exam_id = await session.scalar(
        select(TimedExamSession.id)
        .where(
            TimedExamSession.level == level,
            TimedExamSession.status == "pool_ready",
        )
        .order_by(TimedExamSession.created_at)
        .limit(1)
    )
    if exam_id is None:
        if generation_enabled():
            schedule_refill(level)
        return None

    now = datetime.now(UTC)
    claimed = await session.execute(
        update(TimedExamSession)
        .where(
            TimedExamSession.id == exam_id,
            TimedExamSession.status == "pool_ready",
        )
        .values(status="ready", updated_at=now)
    )
    if claimed.rowcount != 1:
        await session.rollback()
        return None
    exam = await session.get(TimedExamSession, exam_id)
    if exam is None or not exam.content_json:
        await session.rollback()
        return None
    exam.phase = "ready"
    exam.response_json = json.dumps(
        {"writing": "", "listening": {}, "reading": {}, "translation": ""},
        ensure_ascii=False,
    )
    exam.result_json = None
    exam.error_message = None
    exam.started_at = None
    exam.writing_submitted_at = None
    exam.listening_submitted_at = None
    exam.reading_started_at = None
    exam.completed_at = None
    exam.listening_core_seconds = None
    exam.total_seconds = None
    exam.created_at = now
    exam.updated_at = now
    await session.commit()
    await session.refresh(exam)
    log.info("full mock candidate claimed: %s -> %s", level, exam.id)
    schedule_refill(level)
    return exam


async def refill_candidate(level: str) -> None:
    """Ensure a complete paper is ready for one level."""
    if level not in LEVELS or not generation_enabled():
        return
    async with async_session_factory() as session:
        ready = await session.scalar(
            select(TimedExamSession.id).where(
                TimedExamSession.level == level,
                TimedExamSession.status == "pool_ready",
                TimedExamSession.content_json.is_not(None),
            ).limit(1)
        )
        if ready is not None:
            return

        # Reuse a candidate left in the building state by a previous process;
        # otherwise create a private row that no learner endpoint can access.
        exam = await session.scalar(
            select(TimedExamSession)
            .where(
                TimedExamSession.level == level,
                TimedExamSession.status == "pool_building",
            )
            .order_by(TimedExamSession.created_at.desc())
            .limit(1)
        )
        if exam is None:
            exam = TimedExamSession(
                id=uuid.uuid4().hex,
                user_id=1,
                level=level,
                status="pool_building",
                phase="ready",
                response_json=json.dumps(
                    {"writing": "", "listening": {}, "reading": {}, "translation": ""},
                    ensure_ascii=False,
                ),
            )
            session.add(exam)
        else:
            exam.content_json = None
            exam.error_message = None
        await session.commit()
        exam_id = exam.id

    # prepare_exam owns its session because generation takes several minutes.
    try:
        await prepare_exam(exam_id, ready_status="pool_ready")
    except Exception as exc:
        problem = generation_guard.record_failure(exc)
        async with async_session_factory() as session:
            result = await session.get(TimedExamSession, exam_id)
            if result is not None:
                result.status = "pool_failed"
                result.error_message = problem.detail
                await session.commit()
        log.warning("full mock refill failed for %s: %s", level, problem.detail)
        return

    async with async_session_factory() as session:
        result = await session.get(TimedExamSession, exam_id)
        if result is None or result.status != "pool_ready":
            message = result.error_message if result else "candidate row disappeared"
            problem = generation_guard.generation_problem()
            if problem is None:
                problem = generation_guard.record_failure(message or "")
            if result is not None:
                result.status = "pool_failed"
                result.error_message = (message if message and message.startswith(("第 ", "听力语音生成失败", "未配置可用的主 API 密钥")) else problem.detail)
                await session.commit()
            log.warning("full mock refill failed for %s: %s", level, problem.detail)
            return
        log.info("full mock candidate ready: %s -> %s", level, exam_id)


async def _worker_loop() -> None:
    assert _queue is not None
    while True:
        level = await _queue.get()
        try:
            await refill_candidate(level)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("unexpected full-mock pool error for %s", level)
        finally:
            _queued.discard(level)
            _queue.task_done()


def _ensure_worker() -> None:
    global _queue, _worker
    loop = asyncio.get_running_loop()
    if _queue is None:
        _queue = asyncio.Queue()
    if _worker is None or _worker.done():
        _worker = loop.create_task(_worker_loop(), name="timed-exam-candidate-pool")


def schedule_refill(level: str) -> None:
    if level not in LEVELS or not generation_enabled() or level in _queued:
        return
    _ensure_worker()
    assert _queue is not None
    _queued.add(level)
    _queue.put_nowait(level)


def warm_all_candidates() -> None:
    """Compatibility entry point: wait for a learner to request a level."""


async def pool_status(
    session: AsyncSession, *, prepare_levels: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Optionally prepare each requested level once, never retrying on polls."""
    levels: dict[str, dict[str, Any]] = {}
    for level in LEVELS:
        rows = list(
            (
                await session.scalars(
                    select(TimedExamSession).where(
                        TimedExamSession.level == level,
                        TimedExamSession.status.in_(("pool_ready", "pool_building", "pool_failed")),
                    )
                )
            ).all()
        )
        ready = next(
            (row for row in rows if row.status == "pool_ready" and row.content_json),
            None,
        )
        failed = max(
            (row for row in rows if row.status == "pool_failed"),
            key=lambda row: row.updated_at or row.created_at or datetime.min,
            default=None,
        )
        if level in prepare_levels and ready is None and level not in _auto_requested:
            schedule_refill(level)
            if level in _queued:
                _auto_requested.add(level)
        # Only the current worker can make progress. An interrupted local
        # process may leave a pool_building row, which refill_candidate reuses.
        building = level in _queued
        interrupted = not building and any(row.status == "pool_building" for row in rows)
        last_error = "上次组卷已中断，请重新生成。" if interrupted else (
            failed.error_message if failed else None
        )
        levels[level] = {
            "status": "ready" if ready else "building" if building else "empty",
            "has_candidate": ready is not None,
            "updated_at": (
                ready.updated_at.isoformat() if ready and ready.updated_at else None
            ),
            "last_error": last_error if not ready and not building else None,
        }
    return {"generation_enabled": generation_enabled(), "levels": levels}


async def stop_worker() -> None:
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
    _auto_requested.clear()
