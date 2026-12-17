"""Local study centre: read-through projections, explicit opt-in AI and recommendation feedback."""

import asyncio
import json
import logging
import sqlite3
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.agent.llm_client import get_llm_client
from backend.api.profile import get_settings
from backend.api.pronunciation import owner
from backend.db.models import LearningEvent
from backend.db.session import get_session
from backend.progress.evidence import fresh_material
from backend.progress.insights import build_metrics, in_period, memory_candidates, practice_summary
from backend.progress.recommendations import (
    POLICY,
    catalogue,
    daily_plan,
    due_review,
    public_check,
    public_task,
    resolve_runs,
)
from backend.progress.trail import (
    Level,
    TrailInput,
    all_facts,
    digest,
    events,
    public_fact,
    utc,
    write_event,
)
from backend.vocab import assessment
from backend.vocab.ebbinghaus import study_date

router = APIRouter(prefix="/progress", tags=["personal-learning"])
Db = Depends(get_session)
Browser = Depends(owner)


class Feedback(BaseModel):
    model_config = ConfigDict(extra="forbid")
    level: Level
    id: str = Field(min_length=1, max_length=100)
    action: Literal["skip", "not_now", "dislike", "seen", "start", "stop"]


class Dismiss(BaseModel):
    level: Level
    id: str = Field(pattern="^[a-f0-9]{32}$")


@router.post("/events")
async def ingest(event: TrailInput, session: AsyncSession = Db, browser: str = Browser):
    if not (await get_settings(session))["settings"]["tracking"]:
        return {"stored": False, "disabled": True}
    fields = event.data.model_dump(exclude_none=True)
    # One browser cannot fake a server grade or a recommendation completion.
    inserted = await write_event(
        session, browser, "e:" + event.event_id, event.level, event.module, event.action, fields
    )
    return {"stored": inserted, "duplicate": not inserted}


@router.get("/fresh")
async def fresh(
    level: Level,
    module: Literal["reading", "listening"],
    type: Literal["careful_reading", "banked_cloze", "paragraph_matching"] | None = None,
    session: AsyncSession = Db,
    browser: str = Browser,
):
    return await fresh_material(session, level, module, type, owner_id=browser)


def _memories(facts, rows, now):
    dismissed = {}
    for row in rows:
        if row["action"] == "ignore":
            dismissed.setdefault(row["data"]["id"], utc(row["at"]))
    return memory_candidates(in_period(facts, now, 30), dismissed)


def _public_memories(memories):
    return [{k: m[k] for k in ("id", "module", "text", "source", "at")} for m in memories]


async def _history(session, browser, level, days, now, warnings, unavailable=None):
    rows = await events(session, browser, level, days, now)
    facts = await all_facts(session, browser, level, days, now, rows, warnings, unavailable)
    return rows, facts


def _follow_facts(checks):
    for c in checks:
        f = c["after"]
        if f:
            yield {
                "id": "verified:" + c["id"],
                "module": c["module"],
                "at": f["at"],
                "level": f["level"],
                "kind": "retest",
                "title": "复测 · " + c["title"],
                "detail": c["result"],
                "source": f.get("source"),
                "reason": "关联这次新练习，不再额外增加训练次数。",
                "path": f.get("path"),
            }


async def _overview(session, browser, level, days, minutes, audio, mic, *, now=None, facts_out=None):
    now = now or datetime.now(UTC)
    settings = await get_settings(session)
    prefs = settings["settings"]
    minutes = minutes or prefs["daily_minutes"]
    warnings = []
    unavailable = set()
    rows, facts = await _history(
        session, browser, level, max(2 * days, 60), now, warnings, unavailable
    )
    finished, checks = resolve_runs(rows, facts, now)
    if facts_out is not None:
        # Allow another presentation of the same snapshot without a second DB read.
        facts_out.extend(facts)
    metrics, groups = build_metrics(facts, days, now)
    memories = _memories(facts, rows, now) if prefs["personalized"] else []
    verified = set()
    try:
        verified = await run_in_threadpool(assessment.verified_easy, browser, level)
    except (OSError, sqlite3.Error):
        unavailable.update(("typing", "dictation", "assessment"))
        warnings.append("暂时无法核对词库的跳过设置。")
    due = await due_review(session, level, verified)
    tasks = await catalogue(
        session,
        owner_id=browser,
        level=level,
        prefs=prefs,
        minutes=minutes,
        audio=audio,
        mic=mic,
        now=now,
        days=days,
        facts=facts,
        events=rows,
        metrics=metrics,
        groups=groups,
        memories=memories,
        due=due,
        completed=finished,
        checks=checks if prefs["personalized"] else [],
        warnings=warnings,
        unavailable=unavailable,
        verified=verified,
    )
    evidence = {f["id"]: f for f in facts}
    for task in tasks[:3]:
        task["evidence"] = [
            public_fact(evidence[ref]) for ref in task["evidence_ids"] if ref in evidence
        ]
    if prefs["target_level"] != level and settings["source"] == "user":
        warnings.append("当前查看的级别与备考目标不同，练习和画像按当前级别显示。")
    if not prefs["tracking"]:
        warnings.append("已暂停补充轨迹和推荐反馈，正式作答仍按原有业务保存。")
    summary = practice_summary(facts, now)
    summary.update(due_words=due[0], retests_due=sum(c["status"] == "due" for c in checks))
    view = {
        "level": level,
        "days": days,
        "as_of": now.isoformat(),
        "study_day": study_date(now).isoformat(),
        "minutes": minutes,
        "settings": settings,
        "recommendation": public_task(tasks[0]) if tasks else None,
        "alternatives": [
            {**public_task(t), "plan": daily_plan([t, *(item for item in tasks if item is not t)], minutes)}
            for t in tasks[1:3]
        ],
        "metrics": metrics,
        "recent": [public_fact(f) for f in in_period(facts, now, 7)[:6]],
        "summary": summary,
        "followups": [public_check(c) for c in checks],
        "memories": _public_memories(memories),
        "plan": daily_plan(tasks, minutes),
        "policy_version": POLICY,
        "warnings": list(dict.fromkeys(warnings)),
    }
    return view, tasks


@router.get("/overview")
async def overview(
    level: Level = "cet4",
    days: int = Query(30, ge=7, le=365),
    minutes: int | None = Query(None, ge=5, le=240),
    audio: bool = True,
    mic: bool = True,
    session: AsyncSession = Db,
    browser: str = Browser,
):
    return (await _overview(session, browser, level, days, minutes, audio, mic))[0]


@router.get("/timeline")
async def timeline(
    level: Level = "cet4",
    days: int = Query(30, ge=0, le=3650),
    offset: int = Query(0, ge=0),
    limit: int = Query(30, ge=1, le=100),
    module: str | None = None,
    kind: str | None = None,
    source: str | None = None,
    session: AsyncSession = Db,
    browser: str = Browser,
):
    now = datetime.now(UTC)
    warnings = []
    rows, facts = await _history(session, browser, level, days + 16 if days else 0, now, warnings)
    _, checks = resolve_runs(rows, facts, now)
    facts.extend(_follow_facts(checks))
    items = [
        public_fact(f)
        for f in (in_period(facts, now, days) if days else facts)
        if (not module or f["module"] == module)
        and (not kind or f["kind"] == kind)
        and (not source or f.get("source") == source)
    ]
    items.sort(key=lambda f: utc(f["at"]), reverse=True)
    return {"items": items[offset : offset + limit], "total": len(items), "warnings": warnings}


@router.get("/evidence")
async def evidence(
    level: Level,
    metric: str = Query(max_length=150),
    days: int = Query(30, ge=7, le=365),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    session: AsyncSession = Db,
    browser: str = Browser,
):
    now = datetime.now(UTC)
    _, facts = await _history(session, browser, level, 2 * days, now, [])
    metrics, group = build_metrics(facts, days, now)
    selected = next((x for x in metrics if x["id"] == metric), None)
    if selected is None:
        raise HTTPException(404, "证据已更新，请刷新进度页。")
    return {
        "metric": selected,
        "items": [public_fact(x) for x in group[metric][offset : offset + limit]],
        "total": len(group[metric]),
    }


@router.post("/memories/dismiss")
async def dismiss(body: Dismiss, session: AsyncSession = Db, browser: str = Browser):
    await write_event(
        session,
        browser,
        "ignore:" + digest(body.id, datetime.now(UTC).isoformat()),
        body.level,
        "profile",
        "ignore",
        {"id": body.id},
    )
    return {"ok": True}


@router.delete("/trail")
async def erase(level: Level, session: AsyncSession = Db, browser: str = Browser):
    await session.execute(
        delete(LearningEvent).where(LearningEvent.owner_id == browser, LearningEvent.level == level)
    )
    await session.commit()
    return {"ok": True}


async def _validate_task(info, session, browser):
    try:
        days, minutes, audio, mic = map(int, info.id.split(".")[0].split("-"))
        if not (7 <= days <= 365 and 5 <= minutes <= 240 and audio in (0, 1) and mic in (0, 1)):
            raise ValueError
    except ValueError as err:
        raise HTTPException(409, "请重新选择任务。") from err
    view, tasks = await _overview(
        session, browser, info.level, days, minutes, bool(audio), bool(mic)
    )
    task = next((t for t in tasks if t["id"] == info.id), None)
    if not task:
        raise HTTPException(409, "练习已过期或材料已变化，请刷新。")
    return task, view["settings"]["settings"]["tracking"]


@router.post("/recommendations/feedback")
async def feedback(
    info: Feedback,
    session: AsyncSession = Db,
    browser: str = Browser,
    x_cet_submission: str | None = Header(None, min_length=1, max_length=96),
):
    # No client-provided redirect, capability or score is accepted.
    if info.action == "stop":
        run = await session.get(LearningEvent, (browser, info.id))
        if not run or run.action != "launch" or run.level != info.level:
            raise HTTPException(404, "未找到这次练习。")
        await write_event(
            session,
            browser,
            "stop:" + digest(info.id),
            info.level,
            run.module,
            "stop",
            {"run": info.id},
        )
        return {"ok": True}
    action = "launch" if info.action == "start" else info.action
    event_id = action + ":" + digest(info.level, info.id)
    if action == "launch":
        event_id = "launch:" + digest(info.level, x_cet_submission or datetime.now(UTC).isoformat())
    previous = await session.get(LearningEvent, (browser, event_id))
    if previous and action not in ("launch", "stop"):
        return {"ok": True}
    if previous and json.loads(previous.data_json)["id"] != info.id:
        raise HTTPException(409, "提交编号已用于另一条任务。")
    task, tracking = await _validate_task(info, session, browser)
    payload = {
        k: task[k]
        for k in ("id", "key", "module", "kind", "target", "source", "intensive", "follow", "title")
    }
    if tracking:
        await write_event(session, browser, event_id, info.level, task["module"], action, payload)
    return {
        "ok": True,
        "path": task["path"] if action == "launch" else None,
        "run_id": event_id if tracking and action == "launch" else None,
    }


@router.get("/active")
async def active(
    level: Level, id: str = Query(max_length=96), session: AsyncSession = Db, browser: str = Browser
):
    now = datetime.now(UTC)
    if not (await get_settings(session))["settings"]["tracking"]:
        return {"status": "expired"}
    rows, facts = await _history(session, browser, level, 18, now, [])
    current = next((e for e in rows if e["action"] == "launch"), None)
    if not current or current["id"] != id or now - utc(current["at"]) > timedelta(hours=6):
        return {"status": "expired"}
    completed, checks = resolve_runs(rows, facts, now)
    if any(e["id"] == id for e, _ in completed):
        check = next((c for c in checks if c["id"] == id), None)
        return {"status": "completed", "followup": public_check(check) if check else None}
    if any(r["action"] == "stop" and r["data"]["run"] == id for r in rows):
        return {"status": "expired"}
    return {"status": "active"}


def _context(prefs, level, metrics, memories):
    # Explicit allowlist. No free-text preferences, attempts, raw text or identifiers.
    return {
        "level": level,
        "goal": prefs["target_level"],
        "target": prefs["target_score"],
        "daily_minutes": prefs["daily_minutes"],
        "focus": prefs["focus"],
        "style": prefs["feedback_style"],
        "observations": [m["text"] for m in memories[:5]],
        "outcomes": [
            {"label": m["label"], "scope": m["scope"], "value": m["value"], "samples": m["total"]}
            for m in metrics
            if m["status"] == "observed"
        ][:8],
    }


async def coaching_context(session, browser, level):
    prefs = (await get_settings(session))["settings"]
    if not (prefs["personalized"] and prefs["ai_memory"]):
        return None
    now = datetime.now(UTC)
    rows, facts = await _history(session, browser, level, 60, now, [])
    metrics, _ = build_metrics(facts, 30, now)
    return _context(prefs, level, metrics, _memories(facts, rows, now))


@router.post("/plan")
async def plan(
    level: Level = "cet4",
    minutes: int | None = Query(None, ge=5, le=240),
    audio: bool = True,
    mic: bool = True,
    session: AsyncSession = Db,
    browser: str = Browser,
):
    view, tasks = await _overview(session, browser, level, 30, minutes, audio, mic)
    prefs = view["settings"]["settings"]
    rules = "\n".join(view["plan"])
    if not tasks or not (prefs["ai_memory"] and prefs["personalized"]):
        return {"text": rules, "used_ai": False, "source": "本地规则"}
    context = _context(prefs, level, view["metrics"], view["memories"])
    context.update(plan=view["plan"], minutes=view["minutes"])
    instructions = (
        "你是大学英语备考教练。用中文给上面本地计划补充一条执行建议和一条自检问题，"
        "总共不超过120字。仅使用给定计划中的活动，不更改任务、时长或难度。"
        "不得推测能力、考试分数、学习记录或生成链接。证据不足时说明还需要观察。"
    )
    try:
        async with asyncio.timeout(15):
            result = ""
            async for chunk in get_llm_client().stream(
                messages=[{"role": "user", "content": json.dumps(context, ensure_ascii=False)}],
                system=instructions,
            ):
                result += chunk
                if len(result) > 480:
                    break
            if result.strip() and len(result) <= 480:
                return {
                    "text": rules + "\n\n教练建议\n" + result.strip(),
                    "used_ai": True,
                    "source": "本地计划 · AI 辅助",
                }
    except Exception as exc:  # noqa: BLE001 - provider implementations have different error types
        # Provider messages can contain private prompts and credentials.
        logging.getLogger(__name__).info("Study plan fallback (%s)", type(exc).__name__)
    return {"text": rules, "used_ai": False, "source": "AI 暂不可用，已使用本地规则"}
