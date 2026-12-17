"""Reading-module API for exam imports and future AI-generated practice."""

from __future__ import annotations

import json
import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import distinct, select, update
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import PracticeSession, ReadingAttempt, ReadingExercise, ReadingQuestion, ReadingDiagnosis
from backend.reading.diagnosis import create_diagnosis, public_attempt, state, apply_step
from backend.db.session import get_session
from backend.generation_guard import http_error, record_failure, require_generation
from backend.reading.schemas import (
    GenerateReadingRequest,
    INSTRUCTIONS,
    TYPE_LABELS,
    ReadingLevel,
    ReadingSubmission,
    ReadingType,
)
from backend.reading.pool import claim_candidate, pool_status, schedule_refill
from backend.reading.service import create_generated_exercise

router = APIRouter(prefix="/reading", tags=["reading"])
log = logging.getLogger("cet-agent.reading.api")


@router.post("/exercises")
async def create_exercise(
    request: GenerateReadingRequest,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """Claim a ready candidate or generate now, then refill in background."""
    claimed = None if request.use_memory else await claim_candidate(
        session,
        level=request.level,
        exercise_type=request.exercise_type,
        topic_hint=request.topic_hint,
    )
    if claimed is not None:
        exercise, questions = claimed
        schedule_refill(
            level=request.level,
            exercise_type=request.exercise_type,
            topic_hint=request.topic_hint,
        )
        result = _public_exercise(exercise, questions)
        result["pool_hit"] = True
        return result

    require_generation()
    try:
        async with asyncio.timeout(175 if request.use_memory else 150):
            exercise = await create_generated_exercise(session, request)
    except TimeoutError as exc:
        await session.rollback()
        raise HTTPException(504, "阅读生成超时，请稍后重试；也可从已生成题目中选择练习") from exc
    except Exception as exc:
        # Keep model/API details out of the client while making the failure
        # explicit; never return a partially generated exercise.
        problem = record_failure(exc)
        await session.rollback()
        log.warning("reading generation failed: %s", problem.detail)
        raise http_error(problem) from exc
    questions = list(
        (
            await session.scalars(
                select(ReadingQuestion)
                .where(ReadingQuestion.exercise_id == exercise.id)
                .order_by(ReadingQuestion.q_no)
            )
        ).all()
    )
    if not request.use_memory:
        schedule_refill(
            level=request.level,
            exercise_type=request.exercise_type,
            topic_hint=request.topic_hint,
        )
    result = _public_exercise(exercise, questions)
    result["pool_hit"] = False
    return result


def _public_exercise(
    exercise: ReadingExercise, questions: list[ReadingQuestion]
) -> dict[str, Any]:
    return {
        "id": exercise.id,
        "source": exercise.source,
        "level": exercise.level,
        "exercise_type": exercise.exercise_type,
        "title": exercise.title,
        "instruction": exercise.instruction,
        "content": json.loads(exercise.content_json),
        "exam_year": exercise.exam_year,
        "exam_month": exercise.exam_month,
        "set_no": exercise.set_no,
        "is_original": exercise.is_original,
        "questions": [
            {
                "id": question.id,
                "q_no": question.q_no,
                "passage_index": question.passage_index,
                "stem": question.stem,
                "options": (
                    json.loads(question.options_json)
                    if question.options_json
                    else None
                ),
            }
            for question in questions
        ],
    }


@router.get("/catalog")
async def catalog(
    level: ReadingLevel,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    years = (
        await session.scalars(
            select(distinct(ReadingExercise.exam_year))
            .where(
                ReadingExercise.source == "exam",
                ReadingExercise.level == level,
                ReadingExercise.exam_year.is_not(None),
            )
            .order_by(ReadingExercise.exam_year.desc())
        )
    ).all()
    return {
        "level": level,
        "years": [year for year in years if year is not None],
        "types": [
            {
                "id": type_id,
                "label": TYPE_LABELS[type_id],
                "question_count": 10,
                "instruction": INSTRUCTIONS[type_id],
            }
            for type_id in TYPE_LABELS
        ],
        "total_questions": 30,
        "time_limit_minutes": 40,
        "score_percent": 35,
        "content_status": "exam_imported" if years else "structure_only",
    }


@router.get("/pool/status")
async def reading_pool_status(
    level: ReadingLevel | None = None,
    exercise_type: ReadingType | None = None,
    session: AsyncSession = Depends(get_session),
) -> list[dict[str, Any]]:
    """Inspect readiness without exposing hidden passages or answers."""
    return await pool_status(
        session,
        level=level,
        exercise_type=exercise_type,
    )


@router.get("/exercises")
async def list_exercises(
    source: Literal["exam", "ai"],
    level: ReadingLevel,
    exercise_type: ReadingType | None = None,
    year: int | None = Query(default=None, ge=2000, le=2100),
    session: AsyncSession = Depends(get_session),
) -> list[dict[str, Any]]:
    query = select(ReadingExercise).where(
        ReadingExercise.source == source,
        ReadingExercise.level == level,
        ReadingExercise.pool_hidden.is_(False),
    )
    if exercise_type:
        query = query.where(ReadingExercise.exercise_type == exercise_type)
    if year is not None:
        query = query.where(ReadingExercise.exam_year == year)
    rows = (await session.scalars(query.order_by(ReadingExercise.created_at.desc()))).all()
    return [
        {
            "id": row.id,
            "source": row.source,
            "level": row.level,
            "exercise_type": row.exercise_type,
            "title": row.title,
            "exam_year": row.exam_year,
            "exam_month": row.exam_month,
            "set_no": row.set_no,
            "is_original": row.is_original,
        }
        for row in rows
    ]


@router.get("/exercises/{exercise_id}")
async def get_exercise(
    exercise_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    exercise = await session.get(ReadingExercise, exercise_id)
    if exercise is None or exercise.pool_hidden:
        raise HTTPException(status_code=404, detail="阅读题目不存在")
    questions = (
        await session.scalars(
            select(ReadingQuestion)
            .where(ReadingQuestion.exercise_id == exercise_id)
            .order_by(ReadingQuestion.q_no)
        )
    ).all()
    return _public_exercise(exercise, list(questions))


@router.post("/attempts")
async def submit_attempt(
    request: ReadingSubmission,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    # Preserve the old idempotency key for retries submitted by pre-trail clients.
    payload = request.model_dump_json(exclude={"assistance"} if request.assistance == "unknown" else set())
    existing = await session.get(ReadingAttempt, request.id)
    if existing is not None:
        if existing.payload_json != payload:
            raise HTTPException(status_code=409, detail="该提交编号已使用，请重新作答")
        return await public_attempt(session, existing)

    exercise = await session.get(ReadingExercise, request.exercise_id)
    if exercise is None or exercise.pool_hidden:
        raise HTTPException(status_code=404, detail="阅读题目不存在")
    all_questions = list(
        (
            await session.scalars(
                select(ReadingQuestion)
                .where(ReadingQuestion.exercise_id == exercise.id)
                .order_by(ReadingQuestion.q_no)
            )
        ).all()
    )
    if request.passage_index is not None:
        if exercise.exercise_type != "careful_reading":
            raise HTTPException(status_code=422, detail="只有仔细阅读按单篇提交")
        questions = [
            question for question in all_questions
            if question.passage_index == request.passage_index
        ]
        if len(questions) != 5:
            raise HTTPException(status_code=409, detail="本篇仔细阅读题目数量不完整")
    else:
        # Keep the complete-section form compatible for older clients. The
        # current frontend always sends passage_index for careful reading.
        questions = all_questions
    expected = {question.q_no for question in questions}
    if set(request.answers) != expected:
        detail = (
            "请完成本篇全部5题后提交"
            if request.passage_index is not None
            else "请完成本部分全部题目后提交"
        )
        raise HTTPException(status_code=422, detail=detail)
    if any(not isinstance(value, str) or not value for value in request.answers.values()):
        raise HTTPException(status_code=422, detail="答案格式不正确")
    content = json.loads(exercise.content_json)
    for question in questions:
        if question.options_json:
            allowed = set(json.loads(question.options_json))
        elif exercise.exercise_type == "banked_cloze":
            allowed = {chr(65 + i) for i in range(len(content.get("word_bank", [])))}
        else:
            allowed = {p["label"].strip("[]").upper() for p in content.get("passages", [])}
        if request.answers[question.q_no].upper() not in allowed:
            raise HTTPException(422, "答案必须是该题的有效选项")

    now = datetime.now(UTC)
    rows: list[dict[str, Any]] = []
    for question in questions:
        user_answer = request.answers[question.q_no]
        rows.append(
            {
                "q_no": question.q_no,
                "passage_index": question.passage_index,
                "user_answer": user_answer,
                "answer": question.answer,
                "is_correct": user_answer.upper() == question.answer.upper(),
                "explanation_zh": question.explanation_zh,
                "evidence": question.evidence,
                "ability_tags": json.loads(question.ability_tags_json or "[]"),
            }
        )
    correct = sum(row["is_correct"] for row in rows)
    result = {
        "id": request.id,
        "exercise_id": exercise.id,
        "source": exercise.source,
        "level": exercise.level,
        "exercise_type": exercise.exercise_type,
        "passage_index": request.passage_index,
        "assistance": request.assistance,
        "created_at": now.isoformat(),
        "correct": correct,
        "total": len(rows),
        "score": round(correct / len(rows) * 100, 1) if rows else 0,
        "questions": rows,
    }
    with session.no_autoflush:
        await create_diagnosis(session, request, exercise, questions, result)
    attempt = ReadingAttempt(
            id=request.id,
            user_id=1,
            exercise_id=exercise.id,
            payload_json=payload,
            result_json=json.dumps(result, ensure_ascii=False),
            duration_ms=request.duration_ms,
        )
    session.add(attempt)
    session.add(
        PracticeSession(
            user_id=1,
            module="reading",
            started_at=now - timedelta(milliseconds=request.duration_ms),
            ended_at=now,
            score=result["score"],
            meta_json=json.dumps(
                {
                    "attempt_id": request.id,
                    "assistance": request.assistance,
                    "exercise_id": exercise.id,
                    "level": exercise.level,
                    "exercise_type": exercise.exercise_type,
                    "passage_index": request.passage_index,
                },
                ensure_ascii=False,
            ),
        )
    )
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await session.get(ReadingAttempt, request.id)
        if existing and existing.payload_json == payload:
            return await public_attempt(session, existing)
        raise HTTPException(409, "提交发生冲突，请刷新后重试")
    return await public_attempt(session, attempt)


@router.get("/attempts/{attempt_id}")
async def get_attempt(attempt_id: str, session: AsyncSession = Depends(get_session)):
    attempt = await session.get(ReadingAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(404, "作答记录不存在")
    return await public_attempt(session, attempt)


@router.get("/attempts/{attempt_id}/diagnosis")
async def get_diagnosis(attempt_id: str, session: AsyncSession = Depends(get_session)):
    row = await session.get(ReadingDiagnosis, attempt_id)
    if row is None:
        raise HTTPException(404, "本次作答没有待诊断错题")
    return state(row, json.loads(row.data_json))


class DiagnosisStep(BaseModel):
    version: int = Field(ge=0)
    action: Literal["start", "locate", "interpret", "skip"]
    quote: str = Field(default="", max_length=4000)
    answer: str = Field(default="", max_length=3)
    unknown_words: list[str] = Field(default_factory=list, max_length=20)


@router.post("/attempts/{attempt_id}/diagnosis/step")
async def diagnosis_step(attempt_id: str, request: DiagnosisStep,
                         session: AsyncSession = Depends(get_session)):
    row = await session.get(ReadingDiagnosis, attempt_id)
    if row is None:
        raise HTTPException(404, "本次作答没有待诊断错题")
    if row.version != request.version:
        raise HTTPException(409, "步骤已更新，请刷新后继续")
    data = json.loads(row.data_json)
    try:
        apply_step(data, request)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    changed = await session.execute(update(ReadingDiagnosis).where(
        ReadingDiagnosis.attempt_id == attempt_id,
        ReadingDiagnosis.version == request.version,
    ).values(data_json=json.dumps(data, ensure_ascii=False), version=request.version + 1),
        execution_options={"synchronize_session": False})
    if changed.rowcount != 1:
        await session.rollback()
        raise HTTPException(409, "步骤已更新，请刷新后继续")
    await session.commit()
    await session.refresh(row)
    return state(row, data)
