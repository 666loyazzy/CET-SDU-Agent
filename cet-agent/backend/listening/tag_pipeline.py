"""LLM tag pipeline for listening passages.

Routes through the judge provider (DeepSeek Flash by default) because tagging
is a short classification job — same rationale as vocab dictation judgment.
The model MUST pick from the 22-word vocab below; anything outside is
discarded silently, so we can trust `tags_json` downstream.

Idempotent: passages that already have tags are skipped unless --force.

    uv run python -m backend.listening.tag_pipeline
    uv run python -m backend.listening.tag_pipeline --level cet6 --force
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import re
from typing import Any

from openai import AsyncOpenAI

from backend.agent.text_client import text_client
from sqlalchemy import select

from backend.agent.openai_compat import chat_completion_controls
from backend.config import settings
from backend.db.models import ListeningPassage
from backend.db.session import async_session_factory

log = logging.getLogger("cet-agent.listening.tag")

TAG_VOCAB: list[str] = [
    "教育", "科技", "环保", "经济",
    "健康", "职场", "文化", "社会",
    "动物", "饮食", "心理", "旅行",
    "艺术", "体育", "家庭", "法律",
    "科研", "时政", "交通", "居住",
    "商业", "历史",
]

SYSTEM_PROMPT = (
    "你是四六级听力真题的主题分类助手。请从下面 22 个类别里，"
    "为给定听力段落选出最相关的 1-3 个类别。\n\n"
    "类别（严格从中选，不要造新词、不要输出其他内容）：\n"
    + "、".join(TAG_VOCAB) + "\n\n"
    '严格输出 JSON：{"tags": ["...", "..."]}。tags 数组包含 1-3 项，'
    "每项必须是上述类别之一。不要输出 JSON 之外的任何字符。"
)


def _parse_tags(content: str) -> list[str]:
    """Best-effort extract a list of tags from the model response. Filters to
    the vocab so misbehaving models can't sneak in freeform terms."""
    try:
        obj = json.loads(content.strip())
    except Exception:
        m = re.search(r"\{[^{}]*\}", content, re.DOTALL)
        if not m:
            return []
        try:
            obj = json.loads(m.group(0))
        except Exception:
            return []
    raw = obj.get("tags") if isinstance(obj, dict) else None
    if not isinstance(raw, list):
        return []
    seen: set[str] = set()
    out: list[str] = []
    for t in raw:
        if isinstance(t, str) and t in TAG_VOCAB and t not in seen:
            seen.add(t)
            out.append(t)
        if len(out) >= 3:
            break
    return out


async def _classify(client: AsyncOpenAI, model: str, base_url: str, transcript: str) -> list[str]:
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"听力段落原文：\n{transcript}\n\n"
                    '请直接输出 JSON，例如：{"tags": ["科技", "职场"]}。'
                ),
            },
        ],
        **chat_completion_controls(
            model=model,
            base_url=base_url,
            max_tokens=500,
            temperature=0,
            json_mode=True,
        ),
    }
    resp = await client.chat.completions.create(**kwargs)
    msg = resp.choices[0].message
    content = getattr(msg, "content", None) or ""
    parsed = _parse_tags(content)
    if not parsed:
        log.debug("raw response: %r", content[:300])
    return parsed


async def _ensure_migrations() -> None:
    from backend.db import engine
    from backend.db.migrate import apply_migrations
    await apply_migrations(engine)


async def tag_passages(
    *, level: str | None = None, force: bool = False, limit: int | None = None
) -> dict[str, Any]:
    route = settings.text_model("judge")
    if not route.api_key:
        raise ValueError("听力标签模型不可用，请检查模型设置。")
    await _ensure_migrations()
    base_url, model = route.base_url, route.model
    client = text_client(route, AsyncOpenAI)

    stats: dict[str, Any] = {
        "total": 0, "skipped": 0, "tagged": 0, "failed": 0,
        "model": model, "level": level or "all",
    }

    async with async_session_factory() as session:
        q = select(ListeningPassage).order_by(ListeningPassage.id)
        if level:
            q = q.where(ListeningPassage.level == level)
        passages = list((await session.scalars(q)).all())
        stats["total"] = len(passages)

        processed = 0
        for p in passages:
            if p.tags_json and not force:
                stats["skipped"] += 1
                continue
            if limit is not None and processed >= limit:
                break
            processed += 1
            try:
                tags = await _classify(client, model, base_url, p.transcript)
            except Exception:
                log.exception("classify passage %d failed", p.id)
                stats["failed"] += 1
                continue
            if not tags:
                log.warning("passage %d: empty/invalid response", p.id)
                stats["failed"] += 1
                continue
            p.tags_json = json.dumps(tags, ensure_ascii=False)
            stats["tagged"] += 1
            log.info("passage %d [%s.%s#%d] -> %s",
                     p.id, p.level, p.section, p.index_in_section, tags)
        await session.commit()

    return stats


def _cli() -> None:
    from backend.model_store import ModelStore

    ap = argparse.ArgumentParser(description="Tag listening passages via LLM.")
    ap.add_argument("--level", default=None, help="cet4 / cet6 / omit for all")
    ap.add_argument("--force", action="store_true", help="re-tag even if tags already set")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()
    ModelStore(settings).load()
    if settings.model_requests_blocked:
        raise SystemExit("无法读取本机模型设置，已停止听力标签生成。")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    result = asyncio.run(tag_passages(level=args.level, force=args.force, limit=args.limit))
    print(result)


if __name__ == "__main__":
    _cli()
