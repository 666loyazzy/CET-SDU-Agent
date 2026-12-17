"""Backfill embeddings for listening passages under entity_type='listening_passage'.

Text source = the raw transcript. Passages run ~100-300 words so a single
DashScope call is well under any token cap. Idempotent per (entity_ref,
model): switching models re-embeds on next run, --force wipes-and-rewrites
under the current one.

CLI:
    uv run python -m backend.listening.embedding_backfill
    uv run python -m backend.listening.embedding_backfill --level cet4 --force
"""

from __future__ import annotations

import argparse
import asyncio
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.db.models import EmbeddingItem, ListeningPassage
from backend.db.session import async_session_factory
from backend.vocab.embedding import embed_texts, load_cli_model_settings, upsert_embedding

log = logging.getLogger("cet-agent.listening.embed")

BATCH_SIZE = 10  # DashScope /v1/embeddings caps inputs per call
ENTITY_TYPE = "listening_passage"


async def _collect(session: AsyncSession, level: str | None) -> list[ListeningPassage]:
    q = select(ListeningPassage).order_by(ListeningPassage.id)
    if level:
        q = q.where(ListeningPassage.level == level)
    return list((await session.scalars(q)).all())


async def _existing_refs(session: AsyncSession, model: str) -> set[str]:
    q = select(EmbeddingItem.entity_ref).where(
        EmbeddingItem.entity_type == ENTITY_TYPE,
        EmbeddingItem.model == model,
    )
    return set((await session.execute(q)).scalars().all())


def _meta_for(p: ListeningPassage) -> dict[str, Any]:
    import json
    tags = json.loads(p.tags_json) if p.tags_json else []
    return {
        "section": p.section,
        "index_in_section": p.index_in_section,
        "set_no": p.set_no,
        "exam_year": p.exam_year,
        "exam_month": p.exam_month,
        "speakers": p.speakers,
        "audio_path": p.audio_path,
        "tags": tags,
    }


async def backfill_passages(
    *, level: str | None = None, force: bool = False, limit: int | None = None
) -> dict[str, Any]:
    route = settings.service_model("embedding")
    stats: dict[str, Any] = {
        "total_candidates": 0,
        "skipped": 0,
        "embedded": 0,
        "failed": 0,
        "model": route.model,
        "level": level or "all",
    }
    async with async_session_factory() as session:
        candidates = await _collect(session, level)
        stats["total_candidates"] = len(candidates)
        existing = set() if force else await _existing_refs(session, route.model)

        pending: list[ListeningPassage] = []
        for p in candidates:
            if str(p.id) in existing:
                stats["skipped"] += 1
                continue
            pending.append(p)
            if limit is not None and len(pending) >= limit:
                break

        log.info(
            "backfill %s: %d candidates, %d pending (%d already embedded)",
            level or "all", stats["total_candidates"], len(pending), stats["skipped"],
        )

        for i in range(0, len(pending), BATCH_SIZE):
            batch = pending[i : i + BATCH_SIZE]
            texts = [p.transcript for p in batch]
            try:
                vectors = await embed_texts(texts, route=route)
            except ValueError:
                log.warning("embedding batch %d failed", i // BATCH_SIZE)
                stats["failed"] += len(batch)
                continue
            for p, vec in zip(batch, vectors, strict=True):
                try:
                    await upsert_embedding(
                        session,
                        entity_type=ENTITY_TYPE,
                        entity_ref=str(p.id),
                        text_content=p.transcript,
                        book_code=p.level,
                        meta=_meta_for(p),
                        embedding=vec,
                        route=route,
                    )
                    stats["embedded"] += 1
                except Exception:
                    log.exception("upsert passage_id=%d failed", p.id)
                    stats["failed"] += 1
            await session.commit()
            log.info(
                "progress: embedded=%d skipped=%d failed=%d",
                stats["embedded"], stats["skipped"], stats["failed"],
            )
    return stats


def _cli() -> None:
    p = argparse.ArgumentParser(description="Backfill listening passage embeddings.")
    p.add_argument("--level", default=None, help="cet4 / cet6 / omit for all")
    p.add_argument("--force", action="store_true")
    p.add_argument("--limit", type=int, default=None)
    args = p.parse_args()
    load_cli_model_settings()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    result = asyncio.run(
        backfill_passages(level=args.level, force=args.force, limit=args.limit)
    )
    print(result)


if __name__ == "__main__":
    _cli()
