"""HTTP endpoints for listening exam sets and AI-generated passages.

Real-exam side (read-only, seeded from disk):
  GET /api/listening/sets                     — index of exam sets
  GET /api/listening/set/{level}/{set_no}     — full set with nested passages+questions
  GET /api/listening/passage/{id}             — single passage detail
  GET /api/listening/audio/{passage_id}       — stream the mp3 (Range-aware)
  GET /api/listening/tags                     — tag usage aggregation (real exam only)

AI-generated side (LLM-authored + MiniMax TTS + LLM analysis):
  POST /api/listening/generated               — claim candidate or generate + refill pool
  GET /api/listening/generated                — list, optional filters
  GET /api/listening/generated/pool/status    — inspect candidate readiness
  DELETE /api/listening/generated/{id}        — remove one (cascades to its questions)
  POST /api/listening/generated/{id}/audio    — (re)synthesize audio for an existing passage
  POST /api/listening/generated/{id}/analysis — (re)generate structured analysis
  POST /api/listening/generated/{id}/analysis/chat — SSE follow-up tutor chat
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import (
    GeneratedListeningPassage,
    GeneratedListeningQuestion,
    ListeningPassage,
    ListeningQuestion,
)
from backend.db.session import get_session
from backend.generation_guard import http_error, record_failure, require_generation
from backend.listening.analyze import generate_analysis, stream_tutor_chat
from backend.listening.generate import supported_sections
from backend.listening.pool import claim_candidate, pool_status, schedule_refill
from backend.listening.service import build_generated_passage
from backend.listening.tag_pipeline import TAG_VOCAB
from backend.listening.tts import synthesize_passage_audio

log = logging.getLogger("cet-agent.listening.api")

router = APIRouter(prefix="/listening", tags=["listening"])


def _passage_dict(p: ListeningPassage, questions: list[ListeningQuestion]) -> dict[str, Any]:
    return {
        "id": p.id,
        "level": p.level,
        "set_no": p.set_no,
        "section": p.section,
        "index_in_section": p.index_in_section,
        "speakers": p.speakers,
        "audio_start_sec": p.audio_start_sec,
        "audio_end_sec": p.audio_end_sec,
        "tags": json.loads(p.tags_json) if p.tags_json else [],
        "transcript": p.transcript,
        "questions": [
            {
                "id": q.id,
                "q_no": q.q_no,
                "stem": q.stem,
                "options": json.loads(q.options_json),
                "answer": None,
            }
            for q in questions
        ],
    }


@router.get("/sets")
async def list_sets(session: AsyncSession = Depends(get_session)) -> list[dict[str, Any]]:
    stmt = (
        select(
            ListeningPassage.level,
            ListeningPassage.set_no,
            ListeningPassage.exam_year,
            ListeningPassage.exam_month,
            func.count(ListeningPassage.id).label("passage_count"),
        )
        .group_by(
            ListeningPassage.level,
            ListeningPassage.set_no,
            ListeningPassage.exam_year,
            ListeningPassage.exam_month,
        )
        .order_by(ListeningPassage.level, ListeningPassage.set_no)
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "level": r.level,
            "set_no": r.set_no,
            "exam_year": r.exam_year,
            "exam_month": r.exam_month,
            "passage_count": r.passage_count,
        }
        for r in rows
    ]


@router.get("/set/{level}/{set_no}")
async def get_set(
    level: str,
    set_no: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    passages = (
        await session.scalars(
            select(ListeningPassage)
            .where(ListeningPassage.level == level, ListeningPassage.set_no == set_no)
            .order_by(ListeningPassage.id)
        )
    ).all()
    if not passages:
        raise HTTPException(status_code=404, detail=f"set {level}/{set_no} not found")
    questions = (
        await session.scalars(
            select(ListeningQuestion)
            .where(ListeningQuestion.passage_id.in_([p.id for p in passages]))
            .order_by(ListeningQuestion.q_no)
        )
    ).all()
    by_pid: dict[int, list[ListeningQuestion]] = {}
    for q in questions:
        by_pid.setdefault(q.passage_id, []).append(q)
    return {
        "level": level,
        "set_no": set_no,
        "exam_year": passages[0].exam_year,
        "exam_month": passages[0].exam_month,
        "passages": [_passage_dict(p, by_pid.get(p.id, [])) for p in passages],
    }


@router.get("/passage/{passage_id}")
async def get_passage(
    passage_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    p = await session.get(ListeningPassage, passage_id)
    if p is None:
        raise HTTPException(status_code=404, detail=f"passage {passage_id} not found")
    qs = (
        await session.scalars(
            select(ListeningQuestion)
            .where(ListeningQuestion.passage_id == passage_id)
            .order_by(ListeningQuestion.q_no)
        )
    ).all()
    return _passage_dict(p, qs)


@router.get("/tags")
async def list_tags(session: AsyncSession = Depends(get_session)) -> list[dict[str, Any]]:
    """Aggregate tag usage across all tagged passages.

    Returns `[{tag, total, cet4, cet6}]` sorted by total desc. Frontend uses
    this to render the topic filter chips in the listening tab header.
    """
    rows = (
        await session.execute(
            select(ListeningPassage.tags_json, ListeningPassage.level).where(
                ListeningPassage.tags_json.is_not(None)
            )
        )
    ).all()
    counts: dict[str, dict[str, int]] = {}
    for tags_json, level in rows:
        try:
            tags = json.loads(tags_json)
        except Exception:
            continue
        for tag in tags:
            if not isinstance(tag, str):
                continue
            c = counts.setdefault(tag, {"total": 0, "cet4": 0, "cet6": 0})
            c["total"] += 1
            c[level] = c.get(level, 0) + 1
    return sorted(
        [{"tag": t, **v} for t, v in counts.items()],
        key=lambda x: (-x["total"], x["tag"]),
    )


@router.get("/audio/{passage_id}")
async def get_audio(
    passage_id: int,
    source: Literal["exam", "ai"] = "exam",
    session: AsyncSession = Depends(get_session),
) -> FileResponse:
    # The two tables may share IDs: select the requested source explicitly.
    audio_path: str | None = None
    p_real = await session.get(ListeningPassage, passage_id) if source == "exam" else None
    if p_real is not None:
        audio_path = p_real.audio_path
    else:
        if source == "exam":
            raise HTTPException(status_code=404, detail="exam passage not found")
        p_gen = await session.get(GeneratedListeningPassage, passage_id)
        if p_gen is None or p_gen.pool_hidden:
            raise HTTPException(status_code=404, detail=f"passage {passage_id} not found")
        audio_path = p_gen.audio_path
        if not audio_path:
            raise HTTPException(status_code=404, detail=f"audio not synthesized for passage {passage_id}")
    audio = Path(audio_path)
    if not audio.exists():
        raise HTTPException(status_code=404, detail=f"audio missing on disk: {audio}")
    # FileResponse handles Range requests, which is what <audio> needs for seek.
    # No `filename` — Starlette would set Content-Disposition: attachment, which
    # is harmless for <audio src> streaming but noisy when hitting the URL directly.
    return FileResponse(
        audio,
        media_type="audio/mpeg",
        # 重新生成音频后浏览器可能吃缓存, 关掉 no-cache 让页面刷新马上拿新版
        headers={"Cache-Control": "no-cache"},
    )


# ---------- AI-generated passages ----------

Level = Literal["cet4", "cet6"]
Section = Literal["news", "conversation", "passage", "recording"]


class GenerateRequest(BaseModel):
    level: Level
    section: Section
    topic_tag: str | None = Field(default=None, max_length=8)
    scene_hint: str | None = Field(default=None, max_length=200)


def _generated_passage_dict(
    p: GeneratedListeningPassage,
    questions: list[GeneratedListeningQuestion],
    *, reveal_analysis: bool = False,
) -> dict[str, Any]:
    """PassageDto-shaped payload so the frontend can render generated and real
    exam passages with the same component. set_no=0 is a virtual value the
    frontend ignores for AI items. `has_audio` is checked at read time — a
    missing/deleted file on disk shows up as False even if audio_path is set."""
    has_audio = bool(p.audio_path) and Path(p.audio_path).exists()
    audio_segments: list[dict[str, Any]] = []
    if p.audio_segments_json:
        try:
            raw_segments = json.loads(p.audio_segments_json)
            if isinstance(raw_segments, list):
                audio_segments = [
                    {
                        **item,
                        "url": f"/api/listening/audio/{p.id}/segment/{item['index']}",
                    }
                    for item in raw_segments
                    if isinstance(item, dict) and isinstance(item.get("index"), int)
                ]
        except (TypeError, ValueError, KeyError):
            log.warning("passage %d: audio_segments_json corrupt, ignoring", p.id)
    analysis: list[dict[str, Any]] | None = None
    if p.analysis_json:
        try:
            analysis = json.loads(p.analysis_json)
        except json.JSONDecodeError:
            log.warning("passage %d: analysis_json corrupt, ignoring", p.id)
            analysis = None
    return {
        "id": p.id,
        "level": p.level,
        "set_no": 0,
        "section": p.section,
        "index_in_section": p.index_in_section,
        "speakers": p.speakers,
        "audio_start_sec": None,
        "audio_end_sec": None,
        "tags": json.loads(p.tags_json) if p.tags_json else [],
        "transcript": p.transcript,
        "questions": [
            {
                "id": q.id,
                "q_no": q.q_no,
                "stem": q.stem,
                "options": json.loads(q.options_json),
                "answer": None,
            }
            for q in questions
        ],
        "is_generated": True,
        "has_audio": has_audio,
        "audio_segments": audio_segments,
        "analysis": analysis if reveal_analysis else None,
        "scene_hint": p.scene_hint,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.post("/generated")
async def create_generated(
    req: GenerateRequest,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    if req.section not in supported_sections(req.level):
        raise HTTPException(status_code=422, detail="当前考试级别不支持该听力题型")
    if req.topic_tag and req.topic_tag not in TAG_VOCAB:
        raise HTTPException(status_code=400, detail="topic_tag must be in TAG_VOCAB")

    # Custom scene hints must be generated exactly as requested. Standard
    # level/section/topic requests can claim a complete background candidate.
    if not req.scene_hint:
        claimed = await claim_candidate(
            session,
            level=req.level,
            section=req.section,
            topic_tag=req.topic_tag,
        )
        if claimed is not None:
            passage, questions = claimed
            schedule_refill(
                level=req.level,
                section=req.section,
                topic_tag=req.topic_tag,
            )
            result = _generated_passage_dict(passage, questions)
            result["pool_hit"] = True
            return result

    require_generation()
    try:
        passage, qs = await build_generated_passage(
            session,
            level=req.level,
            section=req.section,
            topic_tag=req.topic_tag,
            scene_hint=req.scene_hint,
        )
    except Exception as e:
        problem = record_failure(e)
        log.warning("listening generation failed: %s", problem.detail)
        raise http_error(problem) from e

    if not req.scene_hint:
        schedule_refill(
            level=req.level,
            section=req.section,
            topic_tag=req.topic_tag,
        )
    result = _generated_passage_dict(passage, qs)
    result["pool_hit"] = False
    return result


@router.get("/generated/pool/status")
async def generated_pool_status(
    level: str | None = None,
    section: str | None = None,
    session: AsyncSession = Depends(get_session),
) -> list[dict[str, Any]]:
    """Inspect candidate readiness without exposing hidden questions/answers."""
    return await pool_status(session, level=level, section=section)


@router.post("/generated/{passage_id}/audio")
async def regenerate_audio(
    passage_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """(Re)synthesize audio for a generated passage. Overwrites existing file
    if any. Used by the frontend when initial TTS failed or user wants a fresh
    voice-random pick after picking a new male voice."""
    p = await session.get(GeneratedListeningPassage, passage_id)
    if p is None or p.pool_hidden:
        raise HTTPException(status_code=404, detail=f"generated passage {passage_id} not found")
    qs = list((await session.scalars(
        select(GeneratedListeningQuestion)
        .where(GeneratedListeningQuestion.passage_id == p.id)
        .order_by(GeneratedListeningQuestion.q_no)
    )).all())
    try:
        audio_path = await synthesize_passage_audio({
            "id": p.id,
            "level": p.level,
            "speakers": p.speakers,
            "transcript": p.transcript,
            "questions": [
                {"q_no": q.q_no, "stem": q.stem, "options": json.loads(q.options_json)}
                for q in qs
            ],
        })
    except Exception as e:  # noqa: BLE001
        log.exception("TTS regenerate failed for passage %d", passage_id)
        raise HTTPException(status_code=502, detail="语音合成失败，请在模型配置中检查朗读服务。") from e
    p.audio_path = str(audio_path)
    manifest_path = Path(audio_path).with_name(f"{p.id}_segments.json")
    p.audio_segments_json = manifest_path.read_text(encoding="utf-8") if manifest_path.exists() else None
    await session.commit()
    await session.refresh(p)
    return _generated_passage_dict(p, qs)


@router.get("/audio/{passage_id}/segment/{segment_index}")
async def get_generated_audio_segment(
    passage_id: int,
    segment_index: int,
    session: AsyncSession = Depends(get_session),
) -> FileResponse:
    """Stream one generated MiniMax clip without relying on MP3 timestamps."""
    p = await session.get(GeneratedListeningPassage, passage_id)
    if p is None or p.pool_hidden or not p.audio_path or not p.audio_segments_json:
        raise HTTPException(status_code=404, detail="audio segment not found")
    try:
        segments = json.loads(p.audio_segments_json)
        item = next(x for x in segments if x.get("index") == segment_index)
    except (ValueError, TypeError, StopIteration, AttributeError):
        raise HTTPException(status_code=404, detail="audio segment not found") from None
    audio = Path(p.audio_path).parent / f"{passage_id}_segments" / str(item.get("filename", ""))
    if not audio.is_file():
        raise HTTPException(status_code=404, detail="audio segment file missing")
    return FileResponse(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-cache"})


@router.post("/generated/{passage_id}/analysis")
async def regenerate_analysis(
    passage_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """(Re)generate the per-question structured analysis for a generated passage."""
    p = await session.get(GeneratedListeningPassage, passage_id)
    if p is None or p.pool_hidden:
        raise HTTPException(status_code=404, detail=f"generated passage {passage_id} not found")
    qs = list((await session.scalars(
        select(GeneratedListeningQuestion)
        .where(GeneratedListeningQuestion.passage_id == p.id)
        .order_by(GeneratedListeningQuestion.q_no)
    )).all())
    require_generation()
    try:
        analysis = await generate_analysis({
            "id": p.id,
            "level": p.level,
            "section": p.section,
            "speakers": p.speakers,
            "transcript": p.transcript,
            "questions": [
                {
                    "q_no": q.q_no,
                    "stem": q.stem,
                    "options": json.loads(q.options_json),
                    "answer": q.answer,
                }
                for q in qs
            ],
        })
    except Exception as e:  # noqa: BLE001
        problem = record_failure(e)
        log.warning("analysis regenerate failed for passage %d: %s", passage_id, problem.detail)
        raise http_error(problem) from e
    p.analysis_json = json.dumps(analysis, ensure_ascii=False)
    await session.commit()
    await session.refresh(p)
    return _generated_passage_dict(p, qs, reveal_analysis=True)


class TutorChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    history: list[dict[str, str]] = Field(default_factory=list, max_length=40)


async def _sse_from_iter(gen):
    async for evt in gen:
        etype = evt.pop("type", "text")
        payload = json.dumps(evt, ensure_ascii=False)
        yield f"event: {etype}\ndata: {payload}\n\n".encode("utf-8")


@router.post("/generated/{passage_id}/analysis/chat")
async def tutor_chat(
    passage_id: int,
    req: TutorChatRequest,
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    """SSE follow-up chat. Frontend already has the analysis loaded; the LLM
    gets the passage + questions + analysis as context and responds to the
    student's follow-up question."""
    p = await session.get(GeneratedListeningPassage, passage_id)
    if p is None or p.pool_hidden:
        raise HTTPException(status_code=404, detail=f"generated passage {passage_id} not found")
    qs = list((await session.scalars(
        select(GeneratedListeningQuestion)
        .where(GeneratedListeningQuestion.passage_id == p.id)
        .order_by(GeneratedListeningQuestion.q_no)
    )).all())
    passage_dict = {
        "id": p.id,
        "level": p.level,
        "section": p.section,
        "transcript": p.transcript,
        "questions": [
            {
                "q_no": q.q_no,
                "stem": q.stem,
                "options": json.loads(q.options_json),
                "answer": q.answer,
            }
            for q in qs
        ],
    }
    analysis: list[dict[str, Any]] | None = None
    if p.analysis_json:
        try:
            analysis = json.loads(p.analysis_json)
        except json.JSONDecodeError:
            analysis = None
    gen = stream_tutor_chat(passage_dict, analysis, req.history, req.message)
    return StreamingResponse(
        _sse_from_iter(gen),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.get("/generated")
async def list_generated(
    level: str | None = None,
    section: str | None = None,
    tag: str | None = None,
    limit: int = 100,
    session: AsyncSession = Depends(get_session),
) -> list[dict[str, Any]]:
    stmt = (
        select(GeneratedListeningPassage)
        .where(GeneratedListeningPassage.pool_hidden.is_(False))
        .order_by(GeneratedListeningPassage.created_at.desc())
    )
    if level:
        # Keep legacy mismatches in storage, but never let them occupy a
        # slot in a level's practice list.
        stmt = stmt.where(
            GeneratedListeningPassage.level == level,
            GeneratedListeningPassage.section.in_(supported_sections(level)),
        )
    if section:
        stmt = stmt.where(GeneratedListeningPassage.section == section)
    stmt = stmt.limit(min(limit, 500))
    passages = list((await session.scalars(stmt)).all())
    if not passages:
        return []
    q_rows = list((await session.scalars(
        select(GeneratedListeningQuestion)
        .where(GeneratedListeningQuestion.passage_id.in_([p.id for p in passages]))
        .order_by(GeneratedListeningQuestion.q_no)
    )).all())
    by_pid: dict[int, list[GeneratedListeningQuestion]] = {}
    for q in q_rows:
        by_pid.setdefault(q.passage_id, []).append(q)
    items = [_generated_passage_dict(p, by_pid.get(p.id, [])) for p in passages]
    if tag:
        items = [it for it in items if tag in it["tags"]]
    return items


@router.delete("/generated/{passage_id}")
async def delete_generated(
    passage_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    p = await session.get(GeneratedListeningPassage, passage_id)
    if p is None or p.pool_hidden:
        raise HTTPException(status_code=404, detail=f"generated passage {passage_id} not found")
    await session.delete(p)
    await session.commit()
    return {"deleted": passage_id}
