"""Post-submit wrong-answer diagnosis shared by reading and listening."""

from __future__ import annotations

import json
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.listening_practice import material
from backend.db.models import (
    ListeningAttempt,
    ListeningCoach,
    ReadingAttempt,
    ReadingDiagnosis,
    ReadingExercise,
    ReadingQuestion,
    WrongAnswerDiagnosis,
)
from backend.db.session import get_session
from backend.diagnosis.schemas import DiagnosisReport, WrongAnswerContext
from backend.diagnosis.service import diagnose_wrong_answer
from backend.listening.coach import public_attempt
from backend.reading.diagnosis import public_attempt as public_reading_attempt

router = APIRouter(tags=["wrong-answer-diagnosis"])


def _load_json(raw: str | None, default: Any) -> Any:
    try:
        return json.loads(raw or "")
    except (TypeError, ValueError):
        return default


def _answer_text(letter: str, options: dict[str, str], content: dict[str, Any]) -> str:
    if letter in options:
        return options[letter]
    word_bank = content.get("word_bank")
    if isinstance(word_bank, list) and len(letter) == 1 and "A" <= letter <= "O":
        index = ord(letter) - ord("A")
        if index < len(word_bank) and isinstance(word_bank[index], str):
            return word_bank[index]
    return letter


def _paragraph(content: dict[str, Any], label: str) -> str:
    normalized = label.strip("[]").upper()
    for passage in content.get("passages") or []:
        if str(passage.get("label", "")).strip("[]").upper() == normalized:
            return str(passage.get("text", ""))
    return ""


def _reading_source(
    exercise: ReadingExercise,
    question: ReadingQuestion,
    content: dict[str, Any],
    user_answer: str,
) -> str:
    passages = content.get("passages") or []
    if exercise.exercise_type == "paragraph_matching":
        correct = _paragraph(content, question.answer)
        selected = _paragraph(content, user_answer)
        parts = [f"正确段落 [{question.answer}]：{correct}"]
        if selected and user_answer.upper() != question.answer.upper():
            parts.append(f"用户所选段落 [{user_answer}]：{selected}")
        return "\n\n".join(parts)
    if exercise.exercise_type == "banked_cloze":
        text = str(passages[0].get("text", "")) if passages else ""
        marker = f"[{question.q_no}]"
        position = text.find(marker)
        if position >= 0:
            start = max(0, position - 500)
            end = min(len(text), position + len(marker) + 500)
            text = text[start:end]
        return f"上下文：{text}\n词库：{', '.join(content.get('word_bank') or [])}"
    index = max(0, question.passage_index - 1)
    if index < len(passages):
        return str(passages[index].get("text", ""))
    return "\n\n".join(str(item.get("text", "")) for item in passages)


async def _reading_context(
    session: AsyncSession, attempt_id: str, q_no: int
) -> WrongAnswerContext:
    attempt = await session.get(ReadingAttempt, attempt_id)
    if attempt is None or attempt.user_id != 1:
        raise HTTPException(404, "阅读作答记录不存在")
    public = await public_reading_attempt(session, attempt)
    if public.get("revealed") is False:
        raise HTTPException(409, "请先完成或跳过阅读检查并揭晓答案")
    result = _load_json(attempt.result_json, {})
    graded = next((row for row in result.get("questions", []) if row.get("q_no") == q_no), None)
    if graded is None:
        raise HTTPException(404, "该题不在本次作答记录中")
    if graded.get("is_correct") is not False:
        raise HTTPException(422, "只有错题需要诊断")
    exercise = await session.get(ReadingExercise, attempt.exercise_id)
    question = await session.scalar(select(ReadingQuestion).where(
        ReadingQuestion.exercise_id == attempt.exercise_id,
        ReadingQuestion.q_no == q_no,
    ))
    if exercise is None or question is None:
        raise HTTPException(409, "原题已不存在，暂时无法诊断")
    content = _load_json(exercise.content_json, {})
    options = _load_json(question.options_json, {}) if question.options_json else {}
    user_answer = str(graded["user_answer"]).upper()
    correct_answer = str(graded["answer"]).upper()
    question_count = max(len(result.get("questions", [])), 1)
    probe = await session.get(ReadingDiagnosis, attempt.id)
    probe_data = _load_json(probe.data_json, {}) if probe else {}
    return WrongAnswerContext(
        module="reading", attempt_id=attempt.id, q_no=q_no,
        level=exercise.level, exercise_type=exercise.exercise_type,
        question=question.stem, options=options,
        user_answer=user_answer, correct_answer=correct_answer,
        selected_text=_answer_text(user_answer, options, content),
        correct_text=_answer_text(correct_answer, options, content),
        source_text=_reading_source(exercise, question, content, user_answer),
        stored_evidence=question.evidence,
        stored_explanation=question.explanation_zh,
        ability_tags=_load_json(question.ability_tags_json, []),
        behavior={
            "total_duration_ms": attempt.duration_ms,
            "question_count": question_count,
            "average_ms_per_question": round(attempt.duration_ms / question_count),
        },
        probe_trace=(probe_data.get("trace", []) if probe_data.get("q_no") == q_no else []),
    )


def _analysis_for_question(result: dict[str, Any], q_no: int) -> dict[str, Any]:
    analysis = result.get("analysis")
    if not isinstance(analysis, list):
        return {}
    return next((row for row in analysis if isinstance(row, dict) and row.get("q_no") == q_no), {})


async def _listening_context(
    session: AsyncSession, attempt_id: str, q_no: int
) -> WrongAnswerContext:
    attempt = await session.get(ListeningAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(404, "听力作答记录不存在")
    public = await public_attempt(session, attempt)
    if public.get("revealed") is False:
        raise HTTPException(409, "请先完成或跳过诊断并揭晓答案")
    graded = next((row for row in public.get("questions", []) if row.get("q_no") == q_no), None)
    if graded is None:
        raise HTTPException(404, "该题不在本次作答记录中")
    if graded.get("is_correct") is not False:
        raise HTTPException(422, "只有错题需要诊断")
    passage, questions = await material(session, attempt.source, attempt.passage_id)
    question = next((item for item in questions if item.q_no == q_no), None)
    if question is None or not question.answer:
        raise HTTPException(409, "原题或标准答案已不存在，暂时无法诊断")
    options = _load_json(question.options_json, {})
    result = _load_json(attempt.result_json, {})
    payload = _load_json(attempt.payload_json, {})
    analysis = _analysis_for_question(result, q_no)
    coach = await session.get(ListeningCoach, attempt.id)
    coach_data = _load_json(coach.data_json, {}) if coach else {}
    same_probe = coach_data.get("question", {}).get("q_no") == q_no
    tags = _load_json(getattr(passage, "tags_json", None), [])
    if not isinstance(tags, list):
        tags = []
    evidence = analysis.get("evidence", "") if isinstance(analysis, dict) else ""
    explanation = analysis.get("correct_reason", "") if isinstance(analysis, dict) else ""
    user_answer = str(graded["user_answer"]).upper()
    correct_answer = str(graded["answer"]).upper()
    return WrongAnswerContext(
        module="listening", attempt_id=attempt.id, q_no=q_no,
        level=passage.level, exercise_type=passage.section,
        question=question.stem, options=options,
        user_answer=user_answer, correct_answer=correct_answer,
        selected_text=options.get(user_answer, ""), correct_text=options.get(correct_answer, ""),
        source_text=re.sub(r"\s+", " ", passage.transcript).strip(),
        stored_evidence=str(evidence), stored_explanation=str(explanation),
        ability_tags=[str(tag) for tag in tags[:8]],
        behavior={
            "duration_ms": payload.get("duration_ms"),
            "play_count": payload.get("play_count"),
            "pause_count": payload.get("pause_count"),
            "replay_count": payload.get("replay_count"),
            "speech_rate": payload.get("speech_rate"),
            "script_viewed_before_submit": payload.get("script_viewed", False),
        },
        probe_trace=coach_data.get("trace", []) if same_probe else [],
    )


async def _cached(
    session: AsyncSession, module: str, attempt_id: str, q_no: int
) -> WrongAnswerDiagnosis | None:
    return await session.scalar(select(WrongAnswerDiagnosis).where(
        WrongAnswerDiagnosis.module == module,
        WrongAnswerDiagnosis.attempt_id == attempt_id,
        WrongAnswerDiagnosis.q_no == q_no,
    ))


async def _run_and_store(
    session: AsyncSession, context: WrongAnswerContext
) -> dict[str, Any]:
    existing = await _cached(session, context.module, context.attempt_id, context.q_no)
    if existing:
        report = DiagnosisReport.model_validate_json(existing.data_json)
        report.cached = True
        return report.model_dump()
    report = await diagnose_wrong_answer(context)
    # A transient provider outage still gets a useful rule-based report, but
    # it must not permanently block a later real multi-agent retry.
    if report.generated_by == "rule_fallback":
        return report.model_dump()
    session.add(WrongAnswerDiagnosis(
        module=context.module,
        attempt_id=context.attempt_id,
        q_no=context.q_no,
        data_json=report.model_dump_json(),
    ))
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await _cached(session, context.module, context.attempt_id, context.q_no)
        if existing is None:
            raise
        report = DiagnosisReport.model_validate_json(existing.data_json)
        report.cached = True
    return report.model_dump()


async def _with_learning_context(session: AsyncSession, context: WrongAnswerContext,
                                 use_memory: bool) -> dict[str, Any]:
    result = await _run_and_store(session, context)
    # History is attached after diagnosis; it cannot bias this question's analysis.
    if use_memory:
        from backend.diagnosis.memory import prepare_context
        result["learning_context"] = await prepare_context(
            session, context.module, context.level, context.exercise_type,
            exclude_attempt_id=context.attempt_id,
        )
    else:
        result["learning_context"] = {
            "status": "disabled", "memories": [], "note": "本次未读取历史训练线索。",
        }
    return result


@router.post("/reading/attempts/{attempt_id}/questions/{q_no}/supplemental-diagnosis")
async def diagnose_reading(
    attempt_id: str, q_no: int, use_memory: bool = False,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    return await _with_learning_context(
        session, await _reading_context(session, attempt_id, q_no), use_memory,
    )


@router.post("/listening/attempts/{attempt_id}/questions/{q_no}/supplemental-diagnosis")
async def diagnose_listening(
    attempt_id: str, q_no: int, use_memory: bool = False,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    return await _with_learning_context(
        session, await _listening_context(session, attempt_id, q_no), use_memory,
    )
