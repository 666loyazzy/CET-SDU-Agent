"""Persistent listening practice for the single-user local application."""
from datetime import UTC, datetime, timedelta
import json
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import (
    Book, Word, PracticeSession, ListeningAttempt, ListeningSavedWord,
    ListeningPassage, ListeningQuestion, GeneratedListeningPassage,
    GeneratedListeningQuestion,
)
from backend.db.session import get_session
from backend.vocab.service import submit_review
from backend.listening.coach import make_coach, public_attempt

router = APIRouter(prefix="/listening", tags=["listening-practice"])
Source = Literal["exam", "ai"]
Letter = Literal["A", "B", "C", "D"]


async def material(session, source, passage_id):
    model, question = (
        (ListeningPassage, ListeningQuestion) if source == "exam"
        else (GeneratedListeningPassage, GeneratedListeningQuestion)
    )
    passage = await session.get(model, passage_id)
    if passage is None or (
        source == "ai" and getattr(passage, "pool_hidden", False)
    ):
        raise HTTPException(404, "听力材料不存在")
    questions = list((await session.scalars(
        select(question).where(question.passage_id == passage_id).order_by(question.q_no)
    )).all())
    return passage, questions


class Submission(BaseModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{8,64}$")
    source: Source
    passage_id: int = Field(gt=0)
    answers: dict[int, Letter]
    duration_ms: int = Field(ge=0, le=86400000)
    play_count: int = Field(default=0, ge=0, le=100000)
    pause_count: int = Field(default=0, ge=0, le=100000)
    replay_count: int = Field(default=0, ge=0, le=100000)
    speech_rate: float = Field(default=1, ge=0.5, le=2)
    script_viewed: bool | None = None


@router.post("/attempts")
async def submit(req: Submission, session: AsyncSession = Depends(get_session)):
    payload = req.model_dump_json()
    existing = await session.get(ListeningAttempt, req.id)
    if existing:
        if existing.payload_json != payload:
            raise HTTPException(409, "该提交编号已使用，请重新练习")
        return await public_attempt(session, existing)
    passage, questions = await material(session, req.source, req.passage_id)
    if not questions or set(req.answers) != {q.q_no for q in questions}:
        raise HTTPException(422, "请完成本段全部题目后提交")
    rows = [
        {"q_no": q.q_no, "user_answer": req.answers[q.q_no], "answer": q.answer,
         "is_correct": req.answers[q.q_no] == q.answer if q.answer else None}
        for q in questions
    ]
    graded = sum(q["is_correct"] is not None for q in rows)
    correct = sum(q["is_correct"] is True for q in rows)
    now = datetime.now(UTC)
    analysis = None
    if req.source == "ai" and passage.analysis_json:
        try:
            value = json.loads(passage.analysis_json)
            analysis = value if isinstance(value, list) else None
        except (ValueError, TypeError):
            pass  # A stale analysis must never prevent grading/saving answers.
    result = {
        "id": req.id, "source": req.source, "passage_id": req.passage_id,
        "level": passage.level, "section": passage.section,
        "created_at": now.isoformat(), "correct": correct, "graded": graded,
        "total": len(rows), "score": round(correct / graded * 100, 1) if graded else None,
        "questions": rows, "analysis": analysis, "script_viewed": req.script_viewed,
    }
    session.add(ListeningAttempt(
        id=req.id, source=req.source, passage_id=req.passage_id,
        payload_json=payload, result_json=json.dumps(result, ensure_ascii=False),
    ))
    with session.no_autoflush:
        await make_coach(session, req, passage, questions, result)
    session.add(PracticeSession(
        user_id=1, module="listening",
        started_at=now-timedelta(milliseconds=req.duration_ms), ended_at=now,
        score=result["score"],
        meta_json=json.dumps({"attempt_id": req.id, "source": req.source,
                             "passage_id": req.passage_id, "level": passage.level,
                             "section": passage.section, "script_viewed": req.script_viewed}),
    ))
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await session.get(ListeningAttempt, req.id)
        if existing and existing.payload_json == payload:
            return await public_attempt(session, existing)
        raise HTTPException(409, "提交冲突，请重试")
    return await public_attempt(session, await session.get(ListeningAttempt, req.id))


@router.get("/attempts")
async def history(source: Source, passage_id: int = Query(gt=0),
                  session: AsyncSession = Depends(get_session)):
    records = (await session.scalars(
        select(ListeningAttempt).where(
            ListeningAttempt.source == source, ListeningAttempt.passage_id == passage_id
        ).order_by(ListeningAttempt.created_at.desc()).limit(30)
    )).all()
    return [await public_attempt(session, item) for item in records]


class SaveWord(BaseModel):
    source: Source
    passage_id: int = Field(gt=0)
    word: str = Field(pattern=r"^[A-Za-z][A-Za-z'’-]{0,79}$")
    sentence: str = Field(min_length=1, max_length=4000)
    meaning: str = Field(default="", max_length=400)


def saved_dto(item):
    return {"id": item.id, "word": item.word, "meaning": item.meaning,
            "sentence": item.sentence, "level": item.level, "stage": item.stage,
            "next_due_at": item.next_due_at.isoformat(), "word_id": item.word_id,
            "source_module": item.module}


@router.post("/saved-words")
async def save_word(req: SaveWord, session: AsyncSession = Depends(get_session)):
    passage, _ = await material(session, req.source, req.passage_id)
    word = req.word.lower().replace("’", "'")
    if req.sentence not in passage.transcript:
        raise HTTPException(422, "来源句必须属于当前听力原文")
    tokens = [t.lower().replace("’", "'") for t in re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", req.sentence)]
    if word not in tokens:
        raise HTTPException(422, "单词必须出现在来源句中")
    existing = await session.scalar(select(ListeningSavedWord).where(
        ListeningSavedWord.level == passage.level, ListeningSavedWord.word == word
    ))
    if existing:
        return {**saved_dto(existing), "already_saved": True}
    dictionary_word = await session.scalar(select(Word).join(Book).where(
        Book.code == passage.level, Word.en == word
    ))
    meaning = (dictionary_word.zh_full or dictionary_word.zh) if dictionary_word else req.meaning.strip()
    if not meaning:
        raise HTTPException(422, "词库未收录该词，请填写释义后收藏")
    item = ListeningSavedWord(
        level=passage.level, word=word, meaning=meaning,
        sentence=req.sentence, source=req.source, passage_id=req.passage_id,
        word_id=dictionary_word.id if dictionary_word else None, module="listening",
    )
    session.add(item)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        item = await session.scalar(select(ListeningSavedWord).where(
            ListeningSavedWord.level == passage.level, ListeningSavedWord.word == word
        ))
        if item is None:
            raise
        return {**saved_dto(item), "already_saved": True}
    await session.refresh(item)
    return {**saved_dto(item), "already_saved": False}


@router.get("/saved-words")
async def saved_words(level: Literal["cet4", "cet6"], due_only: bool = False,
                      session: AsyncSession = Depends(get_session)):
    query = select(ListeningSavedWord).where(ListeningSavedWord.level == level)
    if due_only:
        query = query.where(ListeningSavedWord.next_due_at <= datetime.now(UTC))
    items = (await session.scalars(query.order_by(ListeningSavedWord.next_due_at))).all()
    return [saved_dto(item) for item in items]


class WordReview(BaseModel):
    remembered: bool


@router.post("/saved-words/{word_id}/review")
async def review_word(word_id: int, req: WordReview,
                      session: AsyncSession = Depends(get_session)):
    item = await session.get(ListeningSavedWord, word_id)
    if item is None:
        raise HTTPException(404, "生词不存在")
    item.stage = min(item.stage + 1, 6) if req.remembered else 1
    item.next_due_at = datetime.now(UTC) + timedelta(days=[0, 1, 2, 4, 7, 15, 30][item.stage])
    if item.word_id:
        # This commits both the listening schedule and the shared vocab review.
        await submit_review(session, 1, item.word_id, req.remembered)
    else:
        await session.commit()
    await session.refresh(item)
    return saved_dto(item)


class SubtitleRequest(BaseModel):
    source: Source
    passage_id: int = Field(gt=0)


@router.post('/subtitles')
async def subtitles(req: SubtitleRequest, session: AsyncSession = Depends(get_session)):
    from backend.listening.subtitles import translated_subtitles
    passage, _ = await material(session, req.source, req.passage_id)
    if not passage.transcript.strip():
        raise HTTPException(422, '这篇材料暂无可翻译的原文。')
    try:
        result = await translated_subtitles(passage.transcript)
    except Exception as exc:
        raise HTTPException(502, '中文译文暂未生成，请稍后重试。') from exc
    return {'source': req.source, 'passage_id': req.passage_id, **result}
