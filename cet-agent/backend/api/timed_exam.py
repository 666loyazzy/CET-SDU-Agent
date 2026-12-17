"""API for generating and running an irreversible, full timed CET mock."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import GeneratedListeningPassage, TimedExamSession
from backend.db.session import get_session
from backend.generation_guard import require_generation
from backend.timed_exam import local_papers
from backend.timed_exam.review import build_review
from backend.timed_exam.papers import (
    claim_paper, list_papers, measure_audio, recording_path, recording_schedule,
)
from backend.timed_exam.service import (
    READING_SECONDS,
    READING_TRANSITION_SECONDS,
    WRITING_SECONDS,
    advance_exam,
    build_listening_schedule,
    change_focus,
    serialize_exam,
    utcnow,
)
from backend.timed_exam.pool import (
    claim_candidate,
    generation_enabled,
    pool_status,
    schedule_refill,
)

router = APIRouter(prefix="/timed-exams", tags=["timed-exam"])


class CreateExamRequest(BaseModel):
    level: Literal["cet4", "cet6"]
    source: Literal["ai", "real"] = "ai"
    local_set: Literal[1, 2] | None = None
    paper_id: str | None = Field(default=None, max_length=40)


class WritingSubmission(BaseModel):
    writing: str = Field(max_length=20000)


class FocusRequest(BaseModel):
    target: str = Field(pattern=r"^(2[6-9]|[34][0-9]|5[0-5]|translation)$")


class AnswerPatch(BaseModel):
    writing: str | None = Field(default=None, max_length=20000)
    listening: dict[str, str] | None = None
    reading: dict[str, str] | None = None
    translation: str | None = Field(default=None, max_length=30000)


async def _get_exam(session: AsyncSession, exam_id: str) -> TimedExamSession:
    # A draft, phase transition and timer switch must observe the preceding commit.
    # SQLite ignores FOR UPDATE, so reserve its write transaction before reading.
    if (session.bind is not None and session.bind.dialect.name == "sqlite"
            and not session.in_transaction()):
        await session.execute(text("BEGIN IMMEDIATE"))
    exam = await session.get(TimedExamSession, exam_id, with_for_update=True)
    if exam is None or exam.status.startswith("pool_"):
        raise HTTPException(status_code=404, detail="模拟考试不存在")
    return exam


@router.get("/papers")
async def get_papers(
    level: Literal["cet4", "cet6"], session: AsyncSession = Depends(get_session),
) -> list[dict]:
    return await list_papers(session, level)


@router.post("")
async def create_exam(
    request: CreateExamRequest,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    if request.local_set is not None:
        if request.paper_id is not None or "source" in request.model_fields_set:
            raise HTTPException(422, "不能同时选择旧版和新版试卷")
        return await local_papers.create_local(session, request.level, request.local_set)
    if request.source == "real":
        if not request.paper_id:
            raise HTTPException(422, "请选择真题套卷")
        return serialize_exam(await claim_paper(session, request.level, request.paper_id))
    if request.paper_id is not None:
        raise HTTPException(422, "AI 组卷无需指定真题")
    exam = await claim_candidate(session, level=request.level)
    if exam is not None:
        payload = serialize_exam(exam)
        payload["pool_hit"] = True
        return payload

    require_generation()
    if not generation_enabled():
        raise HTTPException(
            status_code=503,
            detail="语音服务尚未就绪，暂时无法准备整套试卷。",
        )
    schedule_refill(request.level)
    raise HTTPException(
        status_code=425,
        detail="正在准备本级别的整套试卷，完成后即可领取。",
    )


@router.get("/pool/status")
async def get_pool_status(
    prepare: bool = True,
    level: Literal["cet4", "cet6"] | None = None,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    # Older clients can only poll until a candidate exists; they cannot POST yet.
    status = await pool_status(session, prepare_levels=() if not prepare else (level,) if level else ("cet4", "cet6"))
    for book, item in status["levels"].items():
        item["local_sets"] = sorted(local_papers.available(book))
    return status


@router.get("/{exam_id}")
async def get_exam(
    exam_id: str, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    exam = await _get_exam(session, exam_id)
    await advance_exam(session, exam)
    await session.commit()
    return serialize_exam(exam)


@router.get("/{exam_id}/audio/{passage_id}")
async def get_exam_audio(
    exam_id: str,
    passage_id: int,
    session: AsyncSession = Depends(get_session),
) -> FileResponse:
    """Stream only an audio file belonging to this prepared exam."""
    exam = await _get_exam(session, exam_id)
    await advance_exam(session, exam)
    if exam.phase not in ("listening", "completed") or not exam.content_json:
        await session.commit()
        raise HTTPException(409, "仅听力阶段与交卷后可播放录音")
    content = json.loads(exam.content_json)
    listening = content["listening"]
    if "recording" in listening:
        if passage_id != 1:
            raise HTTPException(404, "这份试卷只有一条原声")
        audio = recording_path(listening["recording"])
    else:
        if passage_id not in {int(p["id"]) for p in listening["passages"]}:
            raise HTTPException(404, "听力音频不属于本试卷")
        if "local_set" in content:
            audio = local_papers.directory() / f"{passage_id}.mp3"
        else:
            passage = await session.get(GeneratedListeningPassage, passage_id)
            if passage is None or not passage.audio_path:
                raise HTTPException(404, "听力音频不存在")
            audio = Path(passage.audio_path)
    await session.commit()
    if not audio.is_file():
        raise HTTPException(status_code=404, detail="听力音频文件缺失")
    return FileResponse(audio, media_type="audio/mpeg", headers={"Cache-Control": "private, no-store"})


@router.post("/{exam_id}/start")
async def start_exam(
    exam_id: str,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    exam = await _get_exam(session, exam_id)
    if exam.status != "ready" or not exam.content_json:
        raise HTTPException(status_code=409, detail="试卷尚未准备完成或已经开始")
    content = json.loads(exam.content_json)
    listening = content["listening"]
    try:
        if "recording" in listening:
            schedule, listening_seconds = recording_schedule(listening)
        else:
            durations = {}
            for item in listening["passages"]:
                if "local_set" in content:
                    durations[item["id"]] = measure_audio(local_papers.directory() / f"{item['id']}.mp3")
                    continue
                passage = await session.get(GeneratedListeningPassage, item["id"])
                if passage is None or not passage.audio_path:
                    raise ValueError("听力录音暂不可用")
                durations[item["id"]] = measure_audio(Path(passage.audio_path))
            schedule, listening_seconds = build_listening_schedule(listening["passages"], durations)
    except (ValueError, OSError) as exc:
        raise HTTPException(422, "无法读取完整听力录音，尚未开始计时。") from exc
    now = utcnow()
    exam.started_at = now
    exam.status = "running"
    exam.phase = "writing"
    exam.listening_core_seconds = listening_seconds
    exam.total_seconds = (
        WRITING_SECONDS + listening_seconds + READING_TRANSITION_SECONDS + READING_SECONDS
    )
    # Before completion result_json safely stores private timing metadata only.
    exam.result_json = json.dumps({"listening_schedule": schedule}, ensure_ascii=False)
    await session.commit()
    return serialize_exam(exam, now)


@router.post("/{exam_id}/submit-writing")
async def submit_writing(
    exam_id: str, request: WritingSubmission, session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    exam = await _get_exam(session, exam_id)
    now = utcnow()
    await advance_exam(session, exam, now)
    if exam.status != "running" or exam.phase != "writing":
        await session.commit()
        raise HTTPException(409, "作文已交卷或尚未开始")
    # Save the final text and lock the phase in one transaction, even on a fast click.
    responses = json.loads(exam.response_json)
    responses["writing"] = request.writing
    exam.response_json = json.dumps(responses, ensure_ascii=False)
    exam.writing_submitted_at = now
    await advance_exam(session, exam, now)
    await session.commit()
    return serialize_exam(exam, now)


@router.post("/{exam_id}/focus")
async def focus_question(
    exam_id: str, request: FocusRequest, session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    exam = await _get_exam(session, exam_id)
    now = utcnow()
    await advance_exam(session, exam, now)
    if exam.phase != "reading":
        await session.commit()
        raise HTTPException(409, "阅读和翻译作答阶段才能切换计时")
    clock = change_focus(exam, request.target, now)
    await session.commit()
    return {"clock": clock, "server_time": now.isoformat()}


@router.patch("/{exam_id}/answers")
async def save_answers(
    exam_id: str,
    request: AnswerPatch,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    exam = await _get_exam(session, exam_id)
    await advance_exam(session, exam)
    supplied = request.model_fields_set
    allowed = {"writing": {"writing"}, "listening": {"listening"},
               "reading": {"reading", "translation"}}
    if exam.status != "running" or not supplied.issubset(allowed.get(exam.phase, set())):
        # Persist an automatic hand-in even when the request was a late autosave.
        await session.commit()
        raise HTTPException(409, "这一部分尚未开始或已经提交，当前无法修改。")
    responses = json.loads(exam.response_json)
    if "writing" in supplied:
        responses["writing"] = request.writing or ""
    if "listening" in supplied:
        for key, value in (request.listening or {}).items():
            if value.upper() not in {"A", "B", "C", "D"}:
                raise HTTPException(status_code=422, detail="听力答案格式错误")
            responses["listening"][str(key)] = value.upper()
    if "reading" in supplied:
        for key, value in (request.reading or {}).items():
            answer = str(value).strip().upper()
            if not answer:
                responses["reading"].pop(str(key), None)
                continue
            if len(answer) > 3:
                raise HTTPException(status_code=422, detail="阅读答案格式错误")
            responses["reading"][str(key)] = answer
    if "translation" in supplied:
        responses["translation"] = request.translation or ""
    exam.response_json = json.dumps(responses, ensure_ascii=False)
    await session.commit()
    return {"saved": True, "phase": exam.phase, "server_time": utcnow().isoformat()}


@router.post("/{exam_id}/enter-reading")
async def enter_reading(
    exam_id: str, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    exam = await _get_exam(session, exam_id)
    now = utcnow()
    await advance_exam(session, exam, now)
    if exam.phase != "transition":
        await session.commit()
        raise HTTPException(status_code=409, detail="当前不能进入阅读模块")
    exam.reading_started_at = now
    await advance_exam(session, exam, now)
    await session.commit()
    return serialize_exam(exam, now)


@router.post("/{exam_id}/finish")
async def finish_exam(
    exam_id: str, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    exam = await _get_exam(session, exam_id)
    now = utcnow()
    await advance_exam(session, exam, now)
    if exam.phase != "completed":
        await session.commit()
        raise HTTPException(status_code=409, detail="总考试时间尚未结束")
    await session.commit()
    return serialize_exam(exam, now)

@router.get("/{exam_id}/review")
async def review_exam(exam_id: str, session: AsyncSession = Depends(get_session)):
    exam = await _get_exam(session, exam_id)
    await advance_exam(session, exam)
    await session.commit()
    if exam.status != "completed" or exam.phase != "completed" or not exam.content_json:
        raise HTTPException(409, "整卷交卷后才可查看复盘")
    return build_review(exam)
