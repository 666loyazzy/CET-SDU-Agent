"""One candidate for a requested listening combination, without topic warm-up."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import (
    GeneratedListeningPassage,
    GeneratedListeningQuestion,
    ListeningGenerationPool,
)
from backend.db.session import async_session_factory
from backend.generation_guard import generation_enabled, record_failure
from backend.listening.service import build_generated_passage, next_visible_index

log = logging.getLogger("cet-agent.listening.pool")

ANY_TOPIC = "__any__"


@dataclass(frozen=True)
class PoolKey:
    level: str
    section: str
    topic_tag: str | None


_queue: asyncio.Queue[PoolKey] | None = None
_worker: asyncio.Task[None] | None = None
_queued: set[PoolKey] = set()


def topic_key(topic_tag: str | None) -> str:
    return topic_tag or ANY_TOPIC


async def claim_candidate(
    session: AsyncSession,
    *,
    level: str,
    section: str,
    topic_tag: str | None,
) -> tuple[GeneratedListeningPassage, list[GeneratedListeningQuestion]] | None:
    """Reveal and return the one ready candidate for an exact pool key."""
    row = await session.scalar(
        select(ListeningGenerationPool).where(
            ListeningGenerationPool.level == level,
            ListeningGenerationPool.section == section,
            ListeningGenerationPool.topic_key == topic_key(topic_tag),
            ListeningGenerationPool.status == "ready",
        )
    )
    if row is None or row.passage_id is None:
        return None

    passage = await session.get(GeneratedListeningPassage, row.passage_id)
    if passage is None or not passage.pool_hidden:
        row.status = "empty"
        row.passage_id = None
        row.last_error = "candidate passage missing or already visible"
        await session.commit()
        return None

    # The local application has one SQLite writer. Changing the row before
    # commit ensures a second request cannot observe it as ready afterwards.
    row.status = "empty"
    row.passage_id = None
    row.last_error = None
    passage.index_in_section = await next_visible_index(session, level, section)
    passage.pool_hidden = False
    passage.created_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(passage)

    questions = list((await session.scalars(
        select(GeneratedListeningQuestion)
        .where(GeneratedListeningQuestion.passage_id == passage.id)
        .order_by(GeneratedListeningQuestion.q_no)
    )).all())
    log.info(
        "candidate claimed: %s/%s/%s -> passage %d",
        level,
        section,
        topic_key(topic_tag),
        passage.id,
    )
    return passage, questions


async def refill_candidate(key: PoolKey) -> None:
    """Ensure one hidden, fully generated passage is ready for ``key``."""
    if not generation_enabled():
        return
    async with async_session_factory() as session:
        row = await session.scalar(
            select(ListeningGenerationPool).where(
                ListeningGenerationPool.level == key.level,
                ListeningGenerationPool.section == key.section,
                ListeningGenerationPool.topic_key == topic_key(key.topic_tag),
            )
        )
        if row is not None and row.status == "ready" and row.passage_id is not None:
            passage = await session.get(GeneratedListeningPassage, row.passage_id)
            if passage is not None and passage.pool_hidden:
                return

        if row is None:
            row = ListeningGenerationPool(
                level=key.level,
                section=key.section,
                topic_key=topic_key(key.topic_tag),
                status="building",
            )
            session.add(row)
        else:
            # A prior process may have stopped while this row was building.
            # The single serial worker safely resumes it on the next queue run.
            row.status = "building"
            row.passage_id = None
            row.last_error = None
        await session.commit()

        try:
            passage, _ = await build_generated_passage(
                session,
                level=key.level,
                section=key.section,
                topic_tag=key.topic_tag,
                scene_hint=None,
                pool_hidden=True,
            )
        except Exception as exc:
            problem = record_failure(exc)
            await session.rollback()
            row = await session.scalar(
                select(ListeningGenerationPool).where(
                    ListeningGenerationPool.level == key.level,
                    ListeningGenerationPool.section == key.section,
                    ListeningGenerationPool.topic_key == topic_key(key.topic_tag),
                )
            )
            if row is not None:
                row.status = "failed"
                row.passage_id = None
                row.last_error = problem.detail
                await session.commit()
            log.warning(
                "candidate refill failed for %s/%s/%s: %s",
                key.level,
                key.section,
                topic_key(key.topic_tag),
                problem.detail,
            )
            return

        row = await session.scalar(
            select(ListeningGenerationPool).where(
                ListeningGenerationPool.level == key.level,
                ListeningGenerationPool.section == key.section,
                ListeningGenerationPool.topic_key == topic_key(key.topic_tag),
            )
        )
        if row is None:
            # Defensive recovery; the row should only disappear through a
            # manual database edit while generation is in progress.
            row = ListeningGenerationPool(
                level=key.level,
                section=key.section,
                topic_key=topic_key(key.topic_tag),
            )
            session.add(row)
        row.status = "ready"
        row.passage_id = passage.id
        row.last_error = None
        await session.commit()
        log.info(
            "candidate ready: %s/%s/%s -> passage %d",
            key.level,
            key.section,
            topic_key(key.topic_tag),
            passage.id,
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
            log.exception("unexpected candidate-pool worker error for %s", key)
        finally:
            _queued.discard(key)
            _queue.task_done()


def _ensure_worker() -> None:
    global _queue, _worker
    loop = asyncio.get_running_loop()
    if _queue is None:
        _queue = asyncio.Queue()
    if _worker is None or _worker.done():
        _worker = loop.create_task(_worker_loop(), name="listening-candidate-pool")


def schedule_refill(
    *,
    level: str,
    section: str,
    topic_tag: str | None,
    warm_all_topics: bool = False,
) -> None:
    """Queue only this key; retain the legacy keyword without bulk warming."""
    if not generation_enabled():
        return
    _ensure_worker()
    assert _queue is not None

    keys = [PoolKey(level, section, topic_tag)]

    for key in keys:
        if key in _queued:
            continue
        _queued.add(key)
        _queue.put_nowait(key)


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
    section: str | None = None,
) -> list[dict[str, Any]]:
    stmt = select(ListeningGenerationPool).order_by(
        ListeningGenerationPool.level,
        ListeningGenerationPool.section,
        ListeningGenerationPool.topic_key,
    )
    if level:
        stmt = stmt.where(ListeningGenerationPool.level == level)
    if section:
        stmt = stmt.where(ListeningGenerationPool.section == section)
    rows = list((await session.scalars(stmt)).all())
    return [
        {
            "level": row.level,
            "section": row.section,
            "topic_tag": None if row.topic_key == ANY_TOPIC else row.topic_key,
            "status": row.status,
            "has_candidate": row.status == "ready" and row.passage_id is not None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
        for row in rows
    ]
