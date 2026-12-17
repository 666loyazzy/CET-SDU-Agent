from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Float, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import Book, Review, Word, WritingDiagnosis


_GRAMMAR = (
    ("主谓一致", r"主谓.{0,4}一致|主语.{0,10}谓语.{0,8}一致|第三人称单数|三单|subject[- ]verb agreement"),
    ("非谓语动词", r"非谓语|不定式|动名词|分词作|gerund|infinitive|participle"),
    ("虚拟语气", r"虚拟语气|subjunctive"),
    ("语态", r"语态|被动式|passive voice"),
    ("时态", r"时态|过去式|过去时|现在时|将来时|完成时|进行时|\btenses?\b"),
    ("冠词", r"冠词|\barticles?\b"),
    ("名词单复数", r"单复数|名词.{0,5}[单复]数|可数名词|复数形式|\b(plural|singular|uncountable)\b"),
    ("从句", r"从句|关系代词|关系副词|\bclauses?\b"),
    ("代词指代", r"代词|指代不清|\bpronouns?\b"),
    ("介词", r"介词|\bprepositions?\b"),
    ("语序", r"语序|倒装|word order"),
    ("比较级与最高级", r"比较级|最高级|comparative|superlative"),
    ("动词形式", r"动词形式|动词原形|情态动词|verb form"),
)
_NON_GRAMMAR = re.compile(
    r"审题|偏题|跑题|内容|论点|论据|论证|段落|篇章|行文|文章结构|结构松散|衔接|连贯|"
    r"拼写|用词重复|词汇丰富|字数|\b(content|coherence|organization|spelling|vocabulary)\b",
    re.I,
)


async def _words(session: AsyncSession, level: str, user_id: int) -> list[dict[str, Any]]:
    rate = cast(Review.forget_num, Float) / Review.total_num
    query = (
        select(Word.en, Word.zh, Word.zh_full, Review.total_num, rate.label("forget_rate"))
        .join(Review, Review.word_id == Word.id)
        .join(Book, Book.id == Word.book_id)
        .where(
            Book.code == ("cet6" if level == "CET-6" else "cet4"),
            Review.user_id == user_id,
            Review.flag < 2,
            Review.total_num > 0,
            Review.forget_num.between(1, Review.total_num),
            func.trim(Word.en) != "",
        )
        .order_by(rate.desc(), Review.forget_num.desc(), Review.last_reviewed_at.desc(), Word.id)
        .limit(6)
    )
    return [
        {
            "word": row.en.strip()[:80],
            "meaning": (row.zh.strip() or row.zh_full.strip())[:100],
            "reviews": row.total_num,
            "forget_rate": row.forget_rate,
        }
        for row in await session.execute(query)
    ]


def _grammar_evidence(snapshot: dict, essay: str):
    groups = snapshot.get("groups")
    entries = groups.get("language") if isinstance(groups, dict) else None
    grouped = isinstance(entries, list)
    if not grouped:
        entries = snapshot["result"].get("evidence")
    if not isinstance(entries, list):
        return
    seen = set()
    for item in entries:
        if not isinstance(item, dict) or item.get("category") != "grammar":
            continue
        if item.get("polarity", "limits" if grouped else None) != "limits":
            continue
        quote, explanation = item.get("quote"), item.get("explanation")
        if not isinstance(quote, str) or not isinstance(explanation, str):
            continue
        quote, explanation = quote.strip(), explanation.strip()
        if not (0 < len(quote) <= 500 and quote in essay and 0 < len(explanation) <= 1000):
            continue
        category = next(
            (name for name, pattern in _GRAMMAR if re.search(pattern, explanation, re.I)),
            None,
        )
        if category is None:
            if _NON_GRAMMAR.search(explanation):
                continue
            category = "其他语法"
        key = (category, " ".join(quote.split()))
        if key not in seen:
            seen.add(key)
            yield category, quote[:100], explanation[:160]


async def exam_letter(session: AsyncSession, level: str, user_id: int) -> dict[str, Any]:
    words = await _words(session, level, user_id)
    query = (
        select(WritingDiagnosis.snapshot_json)
        .where(WritingDiagnosis.level == level, WritingDiagnosis.created_at <= datetime.now(UTC))
        .order_by(WritingDiagnosis.created_at.desc(), WritingDiagnosis.id.desc())
        .execution_options(yield_per=64)
    )
    essays = set()
    counts: Counter[str] = Counter()
    examples = {}
    async for raw in await session.stream_scalars(query):
        try:
            snapshot = json.loads(raw)
        except (TypeError, ValueError, RecursionError):
            continue
        if not isinstance(snapshot, dict) or snapshot.get("level", level) != level:
            continue
        topic, essay, result = snapshot.get("topic"), snapshot.get("essay"), snapshot.get("result")
        if not isinstance(topic, str) or not isinstance(essay, str) or not essay.strip():
            continue
        if not isinstance(result, dict) or result.get("route") == "invalid":
            continue
        identity = " ".join(topic.split()) + "\n" + " ".join(essay.split())
        key = hashlib.sha256(identity.encode()).digest()
        if key in essays:
            continue
        essays.add(key)
        for category, example, advice in _grammar_evidence(snapshot, essay):
            counts[category] += 1
            examples.setdefault(category, {"example": example, "advice": advice})
    grammar = [
        {"category": category, "count": count, **examples[category]}
        for category, count in counts.most_common(6)
    ]
    return {"level": level, "words": words, "grammar": grammar, "essays": len(essays)}
