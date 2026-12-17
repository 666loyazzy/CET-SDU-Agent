"""Similar-word batch lookup on top of the vec store.

Two callers, both from get_user_context:
- top-N recent_error_words enrichment
- focus_words extracted from the user's current chat message

Both need the same pipeline: (word_id, book_code) → cached vector → per-word
kNN in same book → resolve neighbor word_ids to (en, zh, list_no). The vector
fetch and neighbor resolve are batched; the kNN itself is per-source because
sqlite-vec doesn't accept vector-set inputs.

Missing cached vector = silent skip. The runtime-context path can't afford a
per-turn embed API call, and backfill covers all seeded words anyway.
"""

from __future__ import annotations

import struct
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.db.models import Book, Word
from backend.vocab import embedding


async def _resolve_word_ids(
    session: AsyncSession, word_ids: list[int]
) -> dict[int, dict[str, Any]]:
    if not word_ids:
        return {}
    rows = (
        await session.execute(
            select(Word.id, Word.en, Word.zh, Word.list_no).where(Word.id.in_(word_ids))
        )
    ).all()
    return {r.id: {"en": r.en, "zh": r.zh, "list_no": r.list_no} for r in rows}


async def _fetch_vectors_by_word_ids(
    session: AsyncSession, word_ids: list[int], model: str
) -> dict[int, list[float]]:
    if not word_ids:
        return {}
    refs = [str(w) for w in word_ids]
    placeholders = ",".join(f":r{i}" for i in range(len(refs)))
    params = {f"r{i}": r for i, r in enumerate(refs)}
    params["model"] = model
    sql = text(
        f"""
        SELECT e.entity_ref, v.embedding
        FROM embedding_items e
        JOIN vec_embedding_items v ON v.id = e.id
        WHERE e.entity_type = 'word' AND e.model = :model AND e.entity_ref IN ({placeholders})
        """
    )
    rows = (await session.execute(sql, params)).all()
    dim = settings.embedding_dim
    out: dict[int, list[float]] = {}
    for entity_ref, blob in rows:
        try:
            wid = int(entity_ref)
        except ValueError:
            continue
        out[wid] = list(struct.unpack(f"{dim}f", blob))
    return out


async def find_similar_batch(
    session: AsyncSession,
    *,
    word_ids: list[int],
    book_code: str,
    per_word: int = 3,
) -> dict[int, list[dict[str, Any]]]:
    """{word_id: [{en, zh, list_no, distance}]}. Missing vectors → key absent."""
    if not word_ids:
        return {}
    route = settings.service_model("embedding")
    vecs = await _fetch_vectors_by_word_ids(session, word_ids, route.model)
    if not vecs:
        return {}

    all_neighbor_ids: set[int] = set()
    raw_hits: dict[int, list[dict[str, Any]]] = {}
    for wid in word_ids:
        vec = vecs.get(wid)
        if vec is None:
            continue
        hits = await embedding.search_similar(
            session,
            query_vector=vec,
            route=route,
            entity_types=["word"],
            book_code=book_code,
            limit=per_word,
            exclude_ref=("word", str(wid)),
        )
        raw_hits[wid] = hits
        for h in hits:
            try:
                all_neighbor_ids.add(int(h["entity_ref"]))
            except (ValueError, KeyError):
                pass

    words = await _resolve_word_ids(session, list(all_neighbor_ids))
    out: dict[int, list[dict[str, Any]]] = {}
    for wid, hits in raw_hits.items():
        neighbors = []
        for h in hits:
            try:
                nid = int(h["entity_ref"])
            except (ValueError, KeyError):
                continue
            w = words.get(nid)
            if w is None:
                continue
            neighbors.append(
                {
                    "en": w["en"],
                    "zh": w["zh"],
                    "list_no": w["list_no"],
                    "distance": round(h["distance"], 4),
                }
            )
        out[wid] = neighbors
    return out


async def resolve_ens_in_book(
    session: AsyncSession, ens: list[str], book_code: str
) -> list[dict[str, Any]]:
    """Batch (book_code, en) → word record. Preserves input order, drops misses.
    Used to turn `focus_ens` extracted from chat into concrete Word rows."""
    if not ens:
        return []
    book = await session.scalar(select(Book).where(Book.code == book_code))
    if book is None:
        return []
    lowered = [e.lower() for e in ens]
    rows = (
        await session.execute(
            select(Word.id, Word.en, Word.zh, Word.list_no).where(
                Word.book_id == book.id, Word.en.in_(lowered)
            )
        )
    ).all()
    by_en = {r.en: {"id": r.id, "en": r.en, "zh": r.zh, "list_no": r.list_no} for r in rows}
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for e in lowered:
        if e in by_en and e not in seen:
            out.append(by_en[e])
            seen.add(e)
    return out
