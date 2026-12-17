import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api.progress import router
from backend.db.models import (
    Base, Book, ListeningAttempt, ReadingAttempt, ReadingExercise, ReviewEvent,
    TimedExamSession, User, Word, WritingDiagnosis,
)
from backend.db.session import get_session
from backend.progress.score_prediction import (
    QuestionEvidence, VocabularyEvidence, WritingEvidence, estimate_range,
)


def reading_attempt(attempt_id, exercise_id, at, questions, user_id=1):
    return ReadingAttempt(
        id=attempt_id, user_id=user_id, exercise_id=exercise_id, payload_json="{}",
        created_at=at, result_json=json.dumps({"questions": [
            {"q_no": number, "is_correct": correct} for number, correct in questions.items()
        ]}),
    )


@pytest.mark.asyncio
async def test_prediction_uses_recent_unique_results_for_the_requested_level():
    now = datetime.now(UTC)
    yesterday = now - timedelta(days=1)
    old = now - timedelta(days=31)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    sessions = async_sessionmaker(engine)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with sessions() as session:
            session.add_all([User(id=1), User(id=2)])
            for book_id, level in [(1, "cet4"), (2, "cet6")]:
                session.add(Book(id=book_id, code=level, name_zh=level))
                session.add(ReadingExercise(
                    id=book_id, level=level, source="exam", exercise_type="careful_reading",
                    title="Reading", instruction="Choose the answer", content_json="{}",
                ))
            for word_id, book_id in [(1, 1), (2, 1), (3, 1), (4, 2), (5, 1)]:
                session.add(Word(id=word_id, book_id=book_id, list_no=1, index_in_list=word_id,
                                 en=f"word-{word_id}", zh="单词", zh_full="单词"))
            session.add_all(ReviewEvent(user_id=user, word_id=word, remembered=answer, at=at)
                            for user, word, answer, at in [
                                (1, 1, 1, yesterday), (1, 1, 0, now),
                                (1, 2, 1, yesterday), (1, 4, 1, yesterday),
                                (1, 5, 1, old), (2, 5, 1, yesterday),
                            ])
            session.add_all([
                reading_attempt("one-passage", 1, yesterday, {q: q <= 3 for q in range(1, 6)}),
                reading_attempt("repeat-full", 1, now, {q: True for q in range(1, 11)}),
                reading_attempt("old-full", 1, old, {q: False for q in range(1, 11)}),
                reading_attempt("different-user", 1, yesterday, {11: True}, user_id=2),
                reading_attempt("other-level", 2, yesterday, {1: True}),
                ListeningAttempt(id="listening", source="exam", passage_id=1, payload_json="{}",
                                 result_json=json.dumps({"level": "cet4", "questions": [
                                     {"q_no": 1, "is_correct": True},
                                     {"q_no": 2, "is_correct": None},
                                 ]}), created_at=yesterday),
                TimedExamSession(
                    id="mock", user_id=1, level="cet4", status="completed", completed_at=now,
                    content_json=json.dumps({
                        "reading": {"sections": [{"questions": [
                            {"id": "careful-1-1", "q_no": 46, "answer": "A"},
                            {"id": "r-8-11", "q_no": 11, "answer": "B"},
                        ]}]},
                        "listening": {"passages": [{"id": 1, "questions": [
                            {"id": "l-1-1", "q_no": 1, "answer": "C"},
                        ]}]},
                    }),
                    response_json='{"reading":{"46":"A","11":"B"},"listening":{"1":"D"}}',
                ),
                WritingDiagnosis(id="first-essay", level="CET-4", created_at=yesterday,
                                 snapshot_json='{"essay":"Some text", "result":{"score":12}}'),
                WritingDiagnosis(id="same-essay", level="CET-4", created_at=now,
                                 snapshot_json='{"essay":"some  text", "result":{"score":15}}'),
                WritingDiagnosis(id="other-essay", level="CET-6", created_at=now,
                                 snapshot_json='{"essay":"Different text", "result":{"score":14}}'),
            ])
            await session.commit()

        async def get_test_session():
            async with sessions() as session:
                yield session

        app = FastAPI()
        app.include_router(router, prefix="/api")
        app.dependency_overrides[get_session] = get_test_session
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            url = "/api/progress/score-prediction"
            study = {str(word): int(at.timestamp() * 1000) for word, at in [
                (1, now), (3, yesterday), (4, now), (5, old),
            ]}
            response = await client.post(url, json={"level": "cet4", "wordbook_study": study})
            assert response.status_code == 200
            report = response.json()
            assert report["days"] == 30
            assert report["vocabulary"] == {"studied": 3, "reviewed": 2, "remembered": 1}
            # Prior exposure predates this reporting window. The orphaned mock reading
            # question lacks a source. The practice listening attempt omitted script_viewed.
            assert report["reading"] == {"correct": 0, "total": 0}
            assert report["listening"] == {"correct": 0, "total": 1}
            assert report["writing"] == {"count": 1, "average": 15}
            assert report["score"] is None
            assert "校准" in report["note"]

            cet6 = (await client.post(url, json={"level": "cet6"})).json()
            assert cet6["vocabulary"] == {"studied": 1, "reviewed": 1, "remembered": 1}
            assert cet6["reading"] == {"correct": 0, "total": 0}  # Legacy aid condition unknown
            assert cet6["listening"]["total"] == 0
            assert cet6["writing"]["average"] == 14
            assert cet6["score"] is None
            assert (await client.post(url, json={"level": "cet8"})).status_code == 422
    finally:
        await engine.dispose()


def test_estimate_responds_to_accuracy_vocabulary_and_coverage():
    no_vocab = VocabularyEvidence(studied=0, reviewed=0, remembered=0)
    no_listening = QuestionEvidence(correct=0, total=0)
    no_writing = WritingEvidence(count=0, average=None)
    reading = QuestionEvidence(correct=21, total=30)

    assert estimate_range(no_vocab, QuestionEvidence(correct=9, total=9), no_listening, no_writing) is None
    base = estimate_range(no_vocab, reading, no_listening, no_writing)
    improved = estimate_range(no_vocab, QuestionEvidence(correct=25, total=30), no_listening, no_writing)
    studied = estimate_range(VocabularyEvidence(studied=500, reviewed=0, remembered=0), reading,
                             no_listening, no_writing)
    recalled = estimate_range(VocabularyEvidence(studied=500, reviewed=500, remembered=500), reading,
                              no_listening, no_writing)
    measured = estimate_range(no_vocab, reading, QuestionEvidence(correct=17, total=25),
                              WritingEvidence(count=3, average=10))

    assert improved.lower > base.lower
    assert base.lower < studied.lower < recalled.lower
    assert measured.upper - measured.lower < base.upper - base.lower
