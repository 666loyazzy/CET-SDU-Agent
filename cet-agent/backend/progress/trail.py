"""Projection of browser steps, checkpoints and consented, owner-scoped assessments."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.dialects.sqlite import insert

from backend.db.models import LearningEvent
from backend.progress.translation import MODES, describe, identify_repeats
from backend.vocab.ebbinghaus import study_start

Level = Literal["cet4", "cet6"]
Label = Annotated[str, Field(max_length=64, pattern=r"^[a-zA-Z0-9_.:/+-]+$")]
Module = Literal[
    "reading",
    "listening",
    "speaking",
    "writing",
    "exam",
    "vocab",
    "coach",
    "synonyms",
    "typing",
    "dictation",
    "wordbook",
    "phrases",
    "cloze",
    "games",
    "pronunciation",
    "shadowing",
    "rewrite",
    "blocks",
    "upgrade",
    "skills",
    "chat",
    "assessment",
    "translation",
]
NAMES = {
    "reading": "阅读",
    "listening": "听力",
    "speaking": "口语",
    "writing": "作文评审",
    "exam": "限时模考",
    "vocab": "词汇复习",
    "coach": "真题带练",
    "synonyms": "同义星系",
    "typing": "打字",
    "dictation": "默写",
    "wordbook": "背单词",
    "phrases": "短语句式",
    "cloze": "句子填空",
    "games": "故事游戏",
    "pronunciation": "发音训练",
    "shadowing": "跟读",
    "rewrite": "句子升级",
    "blocks": "作文积木",
    "upgrade": "语料升级",
    "skills": "方法市场",
    "chat": "备考对话",
    "assessment": "词汇快测",
    "translation": "翻译",
}
PATHS = {k: "/" + k for k in NAMES}
PATHS.update(
    vocab="/typing",
    chat="/",
    writing="/writing?mode=review",
    upgrade="/writing?mode=practice",
    rewrite="/writing?mode=rewrite",
    blocks="/writing?mode=blocks",
    shadowing="/speaking?mode=shadowing",
    translation="/translation",
    assessment="/typing?assessment=1",
    pronunciation="/pronunciation?tab=words",
)
STEPS = {
    "focus": "关键词",
    "locate": "定位",
    "pair": "同义改写",
    "evidence": "原文证据",
    "answer": "最终答案",
    "recall": "回忆",
}
ACTIONS = {
    "start": "开始",
    "checkpoint": "保存进度",
    "step": "练习步骤",
    "hint": "使用辅助",
    "complete": "完成练习",
    "review": "复习",
    "mark": "手动标记",
    "view": "接触记录",
    "dismiss": "结束",
}
GAMES = {
    "inn",
    "rail",
    "orchard",
    "reef",
    "cinema",
    "forest",
    "museum",
    "news",
    "orbit",
    "clockwork",
    "harbor",
}


class TreeStats(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    own: int = Field(ge=0, le=8)
    routes: list[Annotated[int, Field(ge=0, le=8)]] = Field(min_length=3, max_length=3)
    hints: int = Field(ge=0, le=8)
    issues: int | None = Field(default=None, ge=0, le=12)
    improved: int | None = Field(default=None, ge=0, le=8)


class TrailData(BaseModel):
    tree: TreeStats | None = None
    model_config = ConfigDict(extra="forbid", strict=True)
    activity_id: Annotated[str, Field(max_length=128)] | None = None
    material_id: Annotated[str, Field(max_length=96)] | int | None = None
    step: Label | None = None
    correct: bool | None = None
    assisted: bool | None = None
    duration_ms: int | None = Field(default=None, ge=0, le=86400000)
    index: int | None = Field(default=None, ge=0, le=10_000_000)
    total: int | None = Field(default=None, ge=0, le=10_000_000)
    hits: int | None = Field(default=None, ge=0, le=10_000_000)
    source: Label | None = None
    mode: Label | None = None
    skill: Label | None = None


class TrailInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    level: Level
    module: Module
    event_id: str = Field(min_length=1, max_length=94, pattern=r"^[a-zA-Z0-9_.:-]+$")
    action: Literal[
        "start", "checkpoint", "step", "hint", "complete", "review", "mark", "view", "dismiss"
    ]
    data: TrailData = Field(default_factory=TrailData)


def digest(*parts) -> str:
    return hashlib.sha256(
        json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()[:32]


def utc(at):
    if isinstance(at, str):
        at = datetime.fromisoformat(at)
    return at.replace(tzinfo=UTC) if at.tzinfo is None else at.astimezone(UTC)


async def write_event(session, owner_id, event_id, level, module, action, data):
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False)
    stmt = (
        insert(LearningEvent)
        .values(
            owner_id=owner_id,
            event_id=event_id,
            level=level,
            module=module,
            action=action,
            data_json=encoded,
        )
        .on_conflict_do_nothing()
    )
    added = (await session.execute(stmt)).rowcount
    if not added:
        prev = await session.get(LearningEvent, (owner_id, event_id))
        original = json.loads(prev.data_json)
        if prev.module == "translation":
            original.pop("grade", None)
        if (prev.level, prev.module, prev.action, original) != (
            level,
            module,
            action,
            data,
        ):
            raise HTTPException(409, "提交编号已用于另一条记录。")
    await session.commit()
    return bool(added)


async def events(session, owner_id, level, days, now):
    stmt = select(LearningEvent).where(
        LearningEvent.level == level,
        LearningEvent.owner_id == owner_id,
        LearningEvent.created_at <= now,
    )
    if days:
        stmt = stmt.where(
            or_(
                LearningEvent.created_at >= study_start(now, days),
                LearningEvent.module == "translation",
            )
        )
    rows = await session.scalars(
        stmt.order_by(LearningEvent.created_at.desc(), LearningEvent.event_id)
    )
    records = [
        {
            "id": r.event_id,
            "level": level,
            "module": r.module,
            "action": r.action,
            "at": utc(r.created_at).isoformat(),
            "data": json.loads(r.data_json),
        }
        for r in rows
    ]
    identify_repeats(records)
    if not days:
        return records
    start = study_start(now, days)
    return [r for r in records if utc(r["at"])>=start]


def path_for(module, data):
    material = str(data.get("material_id", ""))
    if module == "games" and material in GAMES:
        return "/games/" + material
    if material.isascii() and material.isdecimal() and len(material) <= 12:
        if module == "listening" and data.get("source") in ("exam", "ai"):
            return f"/listening?source={data['source']}&passage={material}&index={data.get('index', 0)}"
        if module == "coach":
            return f"/coach?case={material}&mode=guide"
        if module == "synonyms":
            return f"/synonyms?star={material}&quiz=1"
        if module == "reading":
            return f"/reading?exercise={material}"
    return PATHS.get(module, "/progress")


def client_facts(rows):
    # Client results describe training only. They cannot establish a formal test score.
    result, checkpoints, first_steps = [], set(), {}
    for row in rows:
        d = row["data"]
        if row["module"] == "coach" and row["action"] == "step" and d.get("activity_id"):
            first_steps[(d.get("material_id"), d["activity_id"], d.get("step"))] = row["id"]
    for row in rows:
        m, action, d = row["module"], row["action"], row["data"]
        if action not in ACTIONS:
            continue
        group = (m, d.get("source"), str(d.get("material_id", "")))
        if action in ("checkpoint", "start") and group in checkpoints:
            continue
        if action in ("complete", "checkpoint", "dismiss"):
            checkpoints.add(group)
        if action == "step" and d.get("activity_id") and m == "coach":
            key = (d.get("material_id"), d["activity_id"], d.get("step"))
            if first_steps[key] != row["id"]:
                continue
        if action == "hint" and d.get("step") == "revealed":
            # The business attempt already covers this post-answer reveal.
            continue
        assisted = action == "hint" or d.get("assisted") is True
        kind = (
            "assisted"
            if assisted
            else "training"
            if action in ("step", "complete", "review")
            else "activity"
        )
        label = STEPS.get(d.get("step"), ACTIONS[action])
        detail = "本浏览器记录"
        if action == "checkpoint" and d.get("index") is not None:
            detail = f"可从第 {d['index'] + 1} 项继续"
        elif "correct" in d:
            detail = "本次练习答对" if d["correct"] else "本次未答对"
        elif action == "mark":
            detail = "手动标记，仅用于调整学习安排"
        elif action == "complete" and d.get("total") and "hits" in d:
            detail = f"训练反馈 {d['hits']}/{d['total']}"
        elif action == "view":
            detail = "仅记录接触，不计入掌握"
        fact = {
            "id": "event:" + row["id"],
            "module": m,
            "at": row["at"],
            "level": row["level"],
            "title": NAMES.get(m, m) + " · " + label,
            "detail": detail,
            "kind": kind,
            "reason": "使用了提示或原文，仅计训练"
            if assisted
            else "本浏览器训练记录，独立于正式评分",
            "path": path_for(m, d),
            "source": d.get("source", "browser"),
            "duration_ms": d.get("duration_ms"),
            "skills": [d["skill"]] if d.get("skill") else [],
            "signals": [],
            "action": action,
            "data": d,
        }
        if d.get("activity_id"):
            fact["session_id"] = m + ":" + d["activity_id"]
        if m == "translation" and d.get("mode") in MODES:
            describe(fact)
        elif m in ("translation", "chat") and action == "complete":
            fact.update(
                path="/?practice=translation" if m == "translation" else "/",
                title="翻译对话 · 参与" if m == "translation" else "备考对话 · 参与",
                detail="完成一轮对话，未保存对话内容。",
                kind="activity",
                reason="只记录参与，不能据此判断能力。",
            )
        result.append(fact)
    return result


def public_fact(f):
    return {
        k: f[k]
        for k in (
            "id",
            "module",
            "at",
            "level",
            "title",
            "detail",
            "kind",
            "source",
            "correct",
            "total",
            "duration_ms",
            "reason",
            "path",
            "skills",
            "signals",
            "score",
            "possible",
            "scene",
        )
        if k in f
    }


def _assessments(owner_id, level):
    """Read only estimates from the currently consented revision, including older tests."""
    from backend.vocab import assessment

    result = []
    with assessment.database() as db:
        prefs = assessment._preferences(db, owner_id, level)
        if not prefs["enabled"]:
            return None
        for row in db.execute(
            """SELECT state FROM assessments WHERE owner=? AND book=?
                    AND status='completed' ORDER BY updated DESC""",
            (owner_id, level),
        ):
            test = json.loads(row["state"])
            if test["revision"] != prefs["revision"] or not test["result"].get("memory_synced"):
                continue
            at = test["completed_at"]
            if isinstance(at, (float, int)):
                at = datetime.fromtimestamp(at, UTC)
            result.append(
                {
                    "id": "test:" + test["id"],
                    "module": "assessment",
                    "level": level,
                    "at": utc(at).isoformat(),
                    "title": "词汇量快测",
                    "detail": f"词义辨认样本 {test['result']['sample_size']} 词",
                    "kind": "assessment",
                    "reason": "本浏览器已允许保存的词义快测，不代表拼写掌握",
                    "path": PATHS["assessment"],
                    "source": "browser",
                }
            )
    return result


def _pronunciation(owner_id, level):
    from backend.api.word_pronunciation import database, preferences

    result = []
    prefs = preferences(owner_id, level)
    if not prefs["enabled"]:
        return None
    with database() as db:
        records = db.execute(
            """SELECT id,created,result,word FROM word_practices
            WHERE owner=? AND book=? AND memory_eligible=1 AND created>=?
            AND status='completed' ORDER BY created DESC""",
            (owner_id, level, prefs["since"]),
        ).fetchall()
    for record in records:
        score = json.loads(record["result"] or "{}").get("score") or {}
        if score.get("status") != "scored" or not isinstance(score.get("total"), (int, float)):
            continue
        result.append(
            {
                "id": "wordvoice:" + record["id"],
                "module": "pronunciation",
                "level": level,
                "at": datetime.fromtimestamp(record["created"], UTC).isoformat(),
                "title": "单词发音训练",
                "kind": "assessment",
                "word_key": digest(record["word"].strip().casefold()),
                "score": score["total"],
                "possible": 100,
                "detail": f"单词跟读 {score['total']}/100",
                "reason": "本浏览器允许记忆的单词测评，不推断整体口语表现",
                "path": PATHS["pronunciation"],
                "source": "browser",
            }
        )
    return result


async def all_facts(session, owner_id, level, days, now, rows, warnings, unavailable=None):
    from backend.progress.evidence import collect_facts

    facts = await collect_facts(session, level, days, now=now, owner_id=owner_id)
    facts.extend(client_facts(rows))
    for module, reader in (("assessment", _assessments), ("pronunciation", _pronunciation)):
        try:
            extra = await run_in_threadpool(reader, owner_id, level)
            if extra is not None:
                facts.extend(
                    f
                    for f in extra
                    if utc(f["at"]) <= now and (not days or utc(f["at"]) >= study_start(now, days))
                )
                continue
        except (OSError, ValueError, TypeError, KeyError, RuntimeError, sqlite3.Error):
            warnings.append(f"本浏览器的{NAMES[module]}记录暂不可用。")
        if unavailable is not None:
            unavailable.add(module)
    return sorted(facts, key=lambda f: utc(f["at"]), reverse=True)
