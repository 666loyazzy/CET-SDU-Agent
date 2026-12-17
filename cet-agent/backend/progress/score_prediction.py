"""Evidence report. The old uncalibrated formula is retained only for offline comparisons."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from statistics import mean
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import Book, ReviewEvent, Word
from backend.progress.evidence import VERSION, collect_facts, utc
from backend.vocab.ebbinghaus import study_start

Level = Literal["cet4", "cet6"]
WINDOW_DAYS = 30
MIN_READING_QUESTIONS = 10
MAX_SCORE = 710


class VocabularyEvidence(BaseModel):
    studied: int
    reviewed: int
    remembered: int


class QuestionEvidence(BaseModel):
    correct: int
    total: int


class WritingEvidence(BaseModel):
    count: int
    average: float | None


class ScoreRange(BaseModel):
    lower: int
    upper: int


class ScorePrediction(BaseModel):
    level: Level
    days: int = WINDOW_DAYS
    max_score: int = MAX_SCORE
    min_reading_questions: int = MIN_READING_QUESTIONS
    vocabulary: VocabularyEvidence
    reading: QuestionEvidence
    listening: QuestionEvidence
    writing: WritingEvidence
    score: ScoreRange | None
    policy_version: str = VERSION
    note: str = "分项仅供练习回顾。缺少翻译量表及真实考试校准，暂停综合估分。"



async def _vocabulary_evidence(
    session: AsyncSession, level: Level, user_id: int, since: datetime, now: datetime,
    wordbook_study: dict[int, datetime],
) -> VocabularyEvidence:
    recent_study = {word_id for word_id, at in wordbook_study.items() if since <= at <= now}
    latest_per_word = (
        select(
            ReviewEvent.word_id,
            ReviewEvent.remembered,
            func.row_number().over(
                partition_by=ReviewEvent.word_id,
                order_by=(ReviewEvent.at.desc(), ReviewEvent.id.desc()),
            ).label("recency"),
        )
        .join(Word, Word.id == ReviewEvent.word_id)
        .join(Book, Book.id == Word.book_id)
        .where(ReviewEvent.user_id == user_id, Book.code == level, ReviewEvent.at.between(since, now))
        .subquery()
    )
    rows = await session.execute(
        select(latest_per_word.c.word_id, latest_per_word.c.remembered)
        .where(latest_per_word.c.recency == 1)
    )
    reviews = {word_id: remembered for word_id, remembered in rows}
    study_only = recent_study - reviews.keys()
    if study_only:
        book_word_ids = await session.scalars(select(Word.id).join(Book).where(Book.code == level))
        study_only.intersection_update(book_word_ids)
    return VocabularyEvidence(
        studied=len(reviews) + len(study_only),
        reviewed=len(reviews),
        remembered=sum(reviews.values()),
    )


def estimate_range(
    vocabulary: VocabularyEvidence,
    reading: QuestionEvidence,
    listening: QuestionEvidence,
    writing: WritingEvidence,
) -> ScoreRange | None:
    if reading.total < MIN_READING_QUESTIONS:
        return None

    # Cap the influence of small samples by how much of a section they cover.
    # Translation currently has no graded evidence, so at most 85% is observed.
    weights_and_rates = [(0.35 * min(reading.total / 30, 1), reading.correct / reading.total)]
    if listening.total:
        weights_and_rates.append((0.35 * min(listening.total / 25, 1), listening.correct / listening.total))
    if writing.average is not None:
        weights_and_rates.append((0.15 * min(writing.count / 3, 1), writing.average / 15))

    coverage = sum(weight for weight, _ in weights_and_rates)
    observed_rate = sum(weight * rate for weight, rate in weights_and_rates) / coverage
    # Keep the projection conservative when whole sections are unobserved.
    center = MAX_SCORE * (0.5 + (observed_rate - 0.5) * (0.6 + 0.4 * coverage))
    # Words viewed in the study plan contribute less than words recalled in a quiz.
    word_signal = vocabulary.remembered + 0.2 * (vocabulary.studied - vocabulary.reviewed)
    center += 15 * word_signal / (100 + word_signal)
    margin = 30 + 100 * (1 - coverage)
    return ScoreRange(
        lower=max(0, math.floor((center - margin) / 5) * 5),
        upper=min(MAX_SCORE, math.ceil((center + margin) / 5) * 5),
    )


async def predict_score(
    session: AsyncSession, *, level: Level, user_id: int,
    wordbook_study: dict[int, datetime] | None = None, now: datetime | None = None, owner_id: str | None = None,
) -> ScorePrediction:
    now = utc(now or datetime.now(UTC))
    since = study_start(now, WINDOW_DAYS)
    facts = await collect_facts(session, level, WINDOW_DAYS, now=now, owner_id=owner_id, user_id=user_id)
    vocabulary = await _vocabulary_evidence(session, level, user_id, since, now, wordbook_study or {})

    def questions(module):
        rows = [f for f in facts if f["module"] == module and f["kind"] == "first"]
        return QuestionEvidence(correct=sum(f["correct"] for f in rows), total=sum(f["total"] for f in rows))

    scores = [f["score"] for f in facts if f["module"] == "writing" and f["kind"] == "assessment"]
    return ScorePrediction(level=level, vocabulary=vocabulary, reading=questions("reading"),
                           listening=questions("listening"),
                           writing=WritingEvidence(count=len(scores), average=mean(scores) if scores else None),
                           score=None)
