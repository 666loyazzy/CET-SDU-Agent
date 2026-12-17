"""Shared unknown-word library for every learning module."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from random import sample
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import (
    Book,
    ListeningSavedWord,
    ReadingAttempt,
    ReadingExercise,
    Word,
)
from backend.db.session import get_session
from backend.vocab.service import submit_review
from backend.vocab.story import (
    GeneratedSavedWordStory,
    StorySeed,
    build_quick_fallback,
    choose_story_theme,
    generate_saved_word_story,
)

router = APIRouter(prefix="/saved-words", tags=["saved-words"])

Level = Literal["cet4", "cet6"]
SourceModule = Literal["listening", "reading", "manual"]
SourceType = Literal["exam", "ai", "manual"]


class SaveSharedWord(BaseModel):
    level: Level
    word: str = Field(pattern=r"^[A-Za-z][A-Za-z'’-]{0,79}$")
    meaning: str = Field(min_length=1, max_length=400)
    example: str = Field(default="", max_length=4000)
    example_translation: str = Field(default="", max_length=4000)
    source_module: SourceModule
    source_type: SourceType
    source_id: int = Field(ge=0)
    attempt_id: str | None = Field(default=None, max_length=64)


class WordReview(BaseModel):
    remembered: bool


class GenerateStoryRequest(BaseModel):
    level: Level
    word_ids: list[int] = Field(default_factory=list, max_length=6)


def _dto(item: ListeningSavedWord) -> dict:
    return {
        "id": item.id,
        "word": item.word,
        "meaning": item.meaning,
        "example": item.sentence,
        "example_translation": item.example_translation or "",
        "level": item.level,
        "source_module": item.module,
        "source_type": item.source,
        "source_id": item.passage_id,
        "stage": item.stage,
        "next_due_at": item.next_due_at.isoformat(),
        "word_id": item.word_id,
    }


async def _validate_reading_source(
    session: AsyncSession, request: SaveSharedWord
) -> None:
    if request.source_module != "reading":
        return
    if not request.attempt_id:
        raise HTTPException(status_code=422, detail="阅读题提交后才能收藏生词")
    attempt = await session.get(ReadingAttempt, request.attempt_id)
    exercise = await session.get(ReadingExercise, request.source_id)
    if (
        attempt is None
        or exercise is None
        or exercise.pool_hidden
        or attempt.exercise_id != exercise.id
        or exercise.level != request.level
    ):
        raise HTTPException(status_code=404, detail="未找到对应的阅读答题记录")


@router.post("")
async def save_word(
    request: SaveSharedWord,
    session: AsyncSession = Depends(get_session),
) -> dict:
    await _validate_reading_source(session, request)
    normalized = request.word.lower().replace("’", "'")
    if request.source_module != "manual" and not request.example.strip():
        raise HTTPException(status_code=422, detail="听力或阅读生词必须保留原句")
    existing = await session.scalar(
        select(ListeningSavedWord).where(
            ListeningSavedWord.level == request.level,
            ListeningSavedWord.word == normalized,
        )
    )
    if existing is not None:
        return {**_dto(existing), "already_saved": True}

    dictionary_word = await session.scalar(
        select(Word)
        .join(Book)
        .where(Book.code == request.level, Word.en == normalized)
    )
    item = ListeningSavedWord(
        level=request.level,
        word=normalized,
        meaning=(dictionary_word.zh_full or dictionary_word.zh)
        if dictionary_word
        else request.meaning.strip(),
        sentence=request.example.strip()
        or f"I want to remember the word {normalized}.",
        example_translation=request.example_translation.strip() or None,
        module=request.source_module,
        source=request.source_type,
        passage_id=request.source_id,
        word_id=dictionary_word.id if dictionary_word else None,
    )
    session.add(item)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await session.scalar(
            select(ListeningSavedWord).where(
                ListeningSavedWord.level == request.level,
                ListeningSavedWord.word == normalized,
            )
        )
        if existing is None:
            raise
        return {**_dto(existing), "already_saved": True}
    await session.refresh(item)
    return {**_dto(item), "already_saved": False}


@router.get("")
async def list_words(
    level: Level,
    source_module: SourceModule | None = None,
    due_only: bool = False,
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    query = select(ListeningSavedWord).where(ListeningSavedWord.level == level)
    if source_module:
        query = query.where(ListeningSavedWord.module == source_module)
    if due_only:
        query = query.where(ListeningSavedWord.next_due_at <= datetime.now(UTC))
    items = (
        await session.scalars(
            query.order_by(ListeningSavedWord.next_due_at, ListeningSavedWord.word)
        )
    ).all()
    return [_dto(item) for item in items]


@router.post("/story", response_model=GeneratedSavedWordStory)
async def generate_story(
    request: GenerateStoryRequest,
    session: AsyncSession = Depends(get_session),
) -> GeneratedSavedWordStory:
    query = select(ListeningSavedWord).where(ListeningSavedWord.level == request.level)
    if request.word_ids:
        query = query.where(ListeningSavedWord.id.in_(request.word_ids))
    items = (await session.scalars(query.order_by(ListeningSavedWord.id))).all()
    if request.word_ids:
        found = {item.id for item in items}
        if found != set(request.word_ids):
            raise HTTPException(status_code=404, detail="部分生词不存在或不属于当前四六级")
        order = {word_id: index for index, word_id in enumerate(request.word_ids)}
        items = sorted(items, key=lambda item: order[item.id])
    else:
        items = sample(list(items), k=min(6, len(items)))
    if not items:
        raise HTTPException(status_code=400, detail="生词库为空，暂时无法生成短文")

    seeds = [
        StorySeed(word=item.word, meaning=item.meaning, example=item.sentence)
        for item in items[:6]
    ]
    theme = choose_story_theme()
    try:
        return await generate_saved_word_story(
            level=request.level,
            theme=theme,
            seeds=seeds,
        )
    except Exception:
        return build_quick_fallback(theme=theme, seeds=seeds)


@router.post("/{saved_word_id}/review")
async def review_word(
    saved_word_id: int,
    request: WordReview,
    session: AsyncSession = Depends(get_session),
) -> dict:
    item = await session.get(ListeningSavedWord, saved_word_id)
    if item is None:
        raise HTTPException(status_code=404, detail="生词不存在")
    item.stage = min(item.stage + 1, 6) if request.remembered else 1
    item.next_due_at = datetime.now(UTC) + timedelta(
        days=[0, 1, 2, 4, 7, 15, 30][item.stage]
    )
    if item.word_id:
        await submit_review(session, 1, item.word_id, request.remembered)
    else:
        await session.commit()
    await session.refresh(item)
    return _dto(item)


@router.delete("/{saved_word_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_word(
    saved_word_id: int,
    session: AsyncSession = Depends(get_session),
) -> Response:
    """Remove a word once the learner confirms it is mastered."""
    item = await session.get(ListeningSavedWord, saved_word_id)
    if item is None:
        raise HTTPException(status_code=404, detail="生词不存在")
    await session.delete(item)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
