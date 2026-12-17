from __future__ import annotations

import asyncio
import json
import logging
import random
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from openai import APITimeoutError
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.config import settings
from backend.db.session import async_session_factory, get_session
from backend.db.models import WritingDiagnosis
from backend.writing.diagnosis import build_diagnosis
from backend.writing.essay_import import EssayImportError, MAX_FILE_BYTES, extract_essay
from backend.progress import log_session
from backend.writing import build_writing_graph
from backend.writing.genres import WRITING_GENRES, get_genre
from backend.writing.llm import DeepSeekWritingRunner
from backend.writing.schemas import (
    MAX_ESSAY_CHARS, MAX_TOPIC_CHARS, EssayInput, TopicGenerateInput, TransitionFeedback, TransitionInput,
    UpgradeDraft, UpgradeFeedback, UpgradeInput, WRITING_MODELS,
)
from backend.writing.topics import WRITING_TOPIC_THEMES, get_theme

log = logging.getLogger("cet-agent.writing")

router = APIRouter(prefix="/writing", tags=["writing"])
import_slots = asyncio.Semaphore(2)


class ImportedWritingText(BaseModel):
    text: str
    used_ocr: bool
    unreadable_pages: list[int]


@router.post("/import", response_model=ImportedWritingText)
async def import_writing_text(
    file: Annotated[UploadFile, File()],
    target: Annotated[Literal["essay", "topic"], Form()] = "essay",
) -> dict:
    try:
        data = await file.read(MAX_FILE_BYTES + 1)
    finally:
        await file.close()
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(413, "单个文件最多 12 MB，请压缩文件或裁剪图片。")
    limit = MAX_TOPIC_CHARS if target == "topic" else MAX_ESSAY_CHARS
    try:
        async with import_slots:
            return await run_in_threadpool(extract_essay, data, file.filename or "", max_chars=limit)
    except EssayImportError as error:
        raise HTTPException(error.status, str(error)) from error


async def load_writing_context(level: str, **kwargs) -> dict:
    """Memory failure must not prevent normal topic generation or grading."""
    try:
        from backend.writing.memory import prepare_context
        async with asyncio.timeout(25):
            async with async_session_factory() as db:
                return await prepare_context(db, level, **kwargs)
    except Exception:
        log.warning("Writing memory unavailable; continuing without history")
        return {"status": "unavailable", "note": "作文记忆暂不可用，已保留普通出题或标准评审结果。",
                "memories": [], "preferences": {}}


def context_for(context: dict, preference_keys: set[str]) -> dict:
    result = {**context, "preferences": {k: v for k, v in context.get("preferences", {}).items()
                                       if k in preference_keys}}
    if result["status"] == "used" and not (result["memories"] or result["preferences"]):
        result.update(status="empty", note="本次没有可用的作文记忆或相关偏好，使用普通流程。")
    return result


def writing_follow_up(context: dict, diagnosis: dict) -> list[dict]:
    """Match only broad categories independently found in the CURRENT essay.

    This is a review checklist, not evidence of recurrence of the same error.
    It never feeds into the scoring graph or modifies the returned scores.
    """
    historical = {m["focus"]: m for m in reversed(context.get("memories", []))}
    follow_up, seen = [], set()
    for group in ("language", "task"):
        for evidence in diagnosis["groups"][group]:
            category = evidence["category"]
            if category not in historical or category in seen:
                continue
            seen.add(category)
            follow_up.append({"focus": category,
                "summary": "本次与历史评审出现同类待核对意见，可优先复查；这不证明同一个错误再次发生。",
                "quote": evidence["quote"],
                "explanation": evidence["explanation"] if context.get("preferences", {}).get("feedback_style") != "concise" else "",
                "source_diagnosis_id": historical[category]["source_diagnosis_id"]})
    return follow_up


async def save_diagnosis(diagnosis: dict, level: str) -> bool:
    try:
        async with async_session_factory() as db:
            await db.merge(WritingDiagnosis(id=diagnosis["id"], level=level,
                           snapshot_json=json.dumps(diagnosis, ensure_ascii=False)))
            await db.commit()
        return True
    except Exception:
        log.exception("writing diagnosis persistence failed")
        return False


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/models")
async def writing_models() -> dict:
    route = settings.text_model("writing")
    models = list(WRITING_MODELS) if route.model.startswith("deepseek-") else []
    if not any(item["id"] == route.model for item in models):
        models.insert(0, {"id": route.model, "name": route.model, "description": ""})
    return {"default": route.model, "models": models, "transition_check": "model" if route.api_key else "local"}


@router.get("/topic-themes")
async def topic_themes() -> dict:
    return {
        "themes": [
            {"id": t.id, "label": t.label, "hint": t.hint} for t in WRITING_TOPIC_THEMES
        ]
    }


@router.get("/topic-genres")
async def topic_genres() -> dict:
    return {
        "genres": [
            {"id": g.id, "label": g.label, "hint": g.hint} for g in WRITING_GENRES
        ]
    }


@router.post("/generate-topic")
async def generate_topic(request: TopicGenerateInput) -> dict:
    themes = [t for t in (get_theme(tid) for tid in request.theme_ids) if t is not None]
    genres = [g for g in (get_genre(gid) for gid in request.genre_ids) if g is not None]
    if not themes:
        themes = [random.choice(WRITING_TOPIC_THEMES)]
    if not genres:
        genres = [random.choice(WRITING_GENRES)]
    context = None
    if request.use_memory:
        context = context_for(await load_writing_context(request.level),
                              set() if request.theme_ids or request.custom_requirement.strip() else {"interests"})
    route = settings.text_model("writing", request.model if "model" in request.model_fields_set else None)
    runner = DeepSeekWritingRunner(model=route.model)
    result = await runner.generate_topic(
        request.level,
        [t.label for t in themes],
        [g.label for g in genres],
        request.custom_requirement,
        **({"learning_context": context} if context and context["status"] == "used" else {}),
    )
    return {
        "topic": result["topic"],
        "theme_ids": [t.id for t in themes],
        "genre_ids": [g.id for g in genres],
        "model": route.model,
        **({"learning_context": context} if context is not None else {}),
    }


@router.post("/upgrade", response_model=UpgradeFeedback)
async def upgrade(request: UpgradeInput) -> dict:
    route = settings.text_model("writing", request.model)
    if not route.api_key:
        raise HTTPException(503, "写作模型尚未配置，暂时无法在线升级语料。")
    try:
        runner = DeepSeekWritingRunner(model=route.model)
        try:
            async with asyncio.timeout(35):
                result = await runner.upgrade(request.model_dump(exclude={"model"}))
        finally:
            async with asyncio.timeout(3):
                await runner.client.close()
        draft = UpgradeDraft.model_validate(result)
        if any(change.before not in request.text for change in draft.changes):
            raise ValueError("Unmatched source quote")
    except (TimeoutError, APITimeoutError):
        raise HTTPException(504, "语料升级超时，请稍后重试。") from None
    except Exception:
        raise HTTPException(502, "未能获得可靠的升级结果，请稍后重试。") from None
    if not draft.upgraded or draft.upgraded.split() == request.text.split():
        raise HTTPException(422, "未找到能保留原意的有效改写，请补充上下文或换一个升级目标。")
    if not draft.changes:
        raise HTTPException(502, "升级结果缺少修改依据，请重试。")
    return {**draft.model_dump(), "mode": "model"}


@router.post("/check-transition", response_model=TransitionFeedback)
async def check_transition(request: TransitionInput) -> dict:
    route = settings.text_model("writing", request.model)
    if not route.api_key:
        raise HTTPException(status_code=503, detail="作文模型尚未配置，语料已保留在草稿。")
    try:
        async with asyncio.timeout(35):
            runner = DeepSeekWritingRunner(model=route.model)
            try:
                return await runner.check_transition(request.model_dump(exclude={"model"}))
            finally:
                await runner.client.close()
    except Exception as exc:
        raise HTTPException(status_code=502, detail="衔接检测没有完成，请重试。") from exc


@router.post("/review-stream")
async def review_stream(request: EssayInput) -> StreamingResponse:
    run_id = str(uuid4())
    route = settings.text_model("writing", request.model if "model" in request.model_fields_set else None)
    # Standard scoring stays blind to history and the memory opt-in flag.
    essay_input = {**request.model_dump(exclude={"use_memory"}), "model": route.model}

    async def events():
        yield _sse("run", {"run_id": run_id, "model": route.model})
        started = datetime.now(UTC)
        final_result: dict | None = None
        try:
            graph = build_writing_graph(DeepSeekWritingRunner(model=route.model))
            config = {"configurable": {"thread_id": run_id}}
            async for update in graph.astream(
                {"essay": essay_input}, config=config, stream_mode="updates"
            ):
                for node, payload in update.items():
                    if isinstance(payload, dict) and "final_result" in payload:
                        final_result = payload["final_result"]
                    yield _sse("node", {"node": node, "data": payload})
        except Exception:
            yield _sse("error", {"run_id": run_id, "message": "评审未完成，请检查「设置 → 模型配置」中的作文评审通道。"})
            return
        # Best-effort session log — never let it break the SSE contract.
        if final_result and final_result.get("route") != "invalid":
            diagnosis = build_diagnosis(run_id, essay_input, final_result)
            # Persist the completed score before optional memory work. A client
            # disconnect during extraction must not discard the finished review.
            saved = await save_diagnosis(diagnosis, request.level)
            if request.use_memory:
                yield _sse("memory_status", {"message": "标准评分已完成，正在整理独立的记忆复习提示…"})
                context = context_for(await load_writing_context(
                    request.level, exclude_essay=request.essay, exclude_topic=request.topic), {"feedback_style"})
                context["follow_up"] = writing_follow_up(context, diagnosis)
                context["note"] += " 历史记忆未参与本次评分；下列提示仅用于评审后的复习。"
                diagnosis["learning_context"] = context
                saved = await save_diagnosis(diagnosis, request.level)
                yield _sse("learning_context", context)
            yield _sse("diagnosis", {**diagnosis, "saved": saved})
            try:
                async with async_session_factory() as db:
                    finished = datetime.now(UTC)
                    await log_session(
                        db,
                        module="writing",
                        score=float(final_result.get("score") or 0),
                        started_at=finished,
                        ended_at=finished,
                        meta={
                            "attempt_id": diagnosis["id"],
                            "review_processing_ms": int((finished - started).total_seconds() * 1000),
                            "level": request.level,
                            "model": route.model,
                            "route": final_result.get("route"),
                            "band": final_result.get("band"),
                            "dimensions": final_result.get("dimensions"),
                            "word_count": len(request.essay.split()),
                        },
                    )
            except Exception as exc:  # pragma: no cover - non-fatal logging
                log.warning("writing session log failed: %s", exc)
        yield _sse("done", {"run_id": run_id})

    return StreamingResponse(events(), media_type="text/event-stream")


@router.get("/diagnoses")
async def list_diagnoses(level: str | None = None, limit: int = Query(20, ge=1, le=100),
                         db: AsyncSession = Depends(get_session)):
    query = select(WritingDiagnosis)
    if level:
        query = query.where(WritingDiagnosis.level == level)
    rows = (await db.scalars(query.order_by(WritingDiagnosis.created_at.desc()).limit(limit))).all()
    return [{"id": row.id, "level": row.level, "created_at": row.created_at.isoformat(),
             "topic": json.loads(row.snapshot_json)["topic"],
             "score": json.loads(row.snapshot_json)["result"]["score"]} for row in rows]


@router.get("/diagnoses/{diagnosis_id}")
async def get_diagnosis(diagnosis_id: str, db: AsyncSession = Depends(get_session)):
    row = await db.get(WritingDiagnosis, diagnosis_id)
    if row is None:
        raise HTTPException(404, "作文诊断记录不存在")
    return {**json.loads(row.snapshot_json), "saved": True}
