"""Regression tests for shared learner evidence. No real learner data or services."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.db.models import (
    Base,
    Book,
    LearningEvent,
    ListeningAttempt,
    PracticeSession,
    ReadingAttempt,
    ReadingDiagnosis,
    ReadingExercise,
    ReadingQuestion,
    Review,
    ReviewEvent,
    TimedExamSession,
    Word,
    WritingDiagnosis,
)
from backend.profile import build_profile
from backend.progress.evidence import collect_facts, fresh_material
from backend.progress.score_prediction import predict_score
from backend.vocab import service
from backend.vocab.ebbinghaus import study_start

NOW = datetime(2026, 5, 10, 21, tzinfo=UTC)


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    await engine.dispose()


def exercise(mid, *, hidden=False):
    return ReadingExercise(
        id=mid,
        level="cet4",
        source="exam",
        exercise_type="careful_reading",
        title="Reading",
        instruction="",
        content_json="{}",
        pool_hidden=hidden,
    )


def reading(key, mid, numbers, *, aid="none", age=0):
    return ReadingAttempt(
        id=key,
        user_id=1,
        exercise_id=mid,
        payload_json="{}",
        created_at=NOW - timedelta(days=age),
        duration_ms=5000,
        result_json=json.dumps(
            {
                "assistance": aid,
                "questions": [
                    {
                        "q_no": number,
                        "is_correct": number > 49,
                        "answer": "C",
                        "ability_tags": ["detail", "detail", "paraphrase"],
                    }
                    for number in numbers
                ],
            }
        ),
    )


def hint(key, mid, at):
    return LearningEvent(
        owner_id="local",
        event_id=key,
        level="cet4",
        module="reading",
        action="hint",
        data_json=json.dumps({"material_id": str(mid), "source": "exam"}),
        created_at=at,
    )


async def test_prior_exposure_across_windows_and_split_passages(db):
    db.add_all(
        [
            exercise(1),
            reading("first", 1, range(46, 51), age=40),
            reading("later", 1, range(46, 56)),
            exercise(2),
            reading("legacy", 2, [46], aid=None),
        ]
    )
    await db.commit()
    facts = {f["id"]: f for f in await collect_facts(db, "cet4", 30, now=NOW)}
    assert "reading:first" not in facts
    assert facts["reading:legacy"]["kind"] == "unknown"
    new = facts["reading:later"]
    assert new["total"] == new["correct"] == new["skill_counts"]["detail"]["total"] == 5
    assert new["materials"] == 1 and new["excluded_counts"] == {"repeat": 5}
    assert new["duration_ms"] == 5000
    prediction = await predict_score(db, level="cet4", user_id=1, now=NOW)
    profile = await build_profile(db, "cet4", 30, now=NOW)
    assert prediction.reading.total == profile["performances"][0]["total"] == 5
    assert prediction.score is None


async def test_before_hint_only_and_browser_isolation(db):
    db.add_all(
        [
            exercise(1),
            exercise(2),
            reading("a", 1, [46], age=1),
            reading("b", 2, [46], age=1),
            hint("before", 1, NOW - timedelta(days=2)),
            hint("after", 2, NOW),
        ]
    )
    await db.commit()
    mine = {f["id"]: f for f in await collect_facts(db, "cet4", 7, now=NOW, owner_id="local")}
    assert mine["reading:a"]["kind"] == "assisted"
    assert mine["reading:b"]["kind"] == "first"
    assert all(
        f["kind"] == "first" for f in await collect_facts(db, "cet4", 7, now=NOW, owner_id="other")
    )


async def test_mock_renumbering_unanswered_unknown_source_and_fresh_material(db):
    mock = TimedExamSession(
        id="m",
        user_id=1,
        level="cet4",
        status="completed",
        completed_at=NOW,
        content_json=json.dumps(
            {
                "reading": {
                    "sections": [
                        {
                            "questions": [
                                {"id": "careful-1-51", "q_no": 46, "answer": "C"},
                                {"id": "careful-2-53", "q_no": 47, "answer": "B"},
                                {"id": "careful-2-54", "q_no": 48, "answer": "C"},
                            ]
                        }
                    ]
                }
            }
        ),
        response_json=json.dumps({"reading": {"46": "C", "47": "B"}, "translation": "PRIVATE"}),
    )
    for mid in range(1, 6):
        db.add(exercise(mid, hidden=mid == 3))
        db.add(
            ReadingQuestion(
                exercise_id=mid,
                q_no=51,
                stem="test",
                answer="C",
                explanation_zh="",
                evidence="",
                ability_tags_json="[]",
            )
        )
    db.add_all([mock, reading("prior", 1, [51], age=40), hint("excluded", 4, NOW)])
    await db.commit()
    rows = await collect_facts(db, "cet4", 30, now=NOW)
    assert sum(f.get("total", 0) for f in rows) == 1
    assert {f["session_id"] for f in rows} == {"exam:m"}
    assert next(f for f in rows if f["module"] == "exam")["unanswered"] == 1
    assert "PRIVATE" not in json.dumps(rows)
    assert (await fresh_material(db, "cet4", "reading", owner_id="local"))["material_id"] == 5
    assert (await fresh_material(db, "cet4", "reading", source="ai"))["material_id"] is None
    assert (await fresh_material(db, "cet6", "reading"))["material_id"] is None


async def test_unrevealed_attempt_does_not_leak_correctness(db):
    db.add_all(
        [
            exercise(1),
            reading("pending", 1, [53]),
            ReadingDiagnosis(
                attempt_id="pending",
                data_json='{"revealed":false,"stage":"offered","cause":"retry_helped"}',
            ),
        ]
    )
    await db.commit()
    result = (await collect_facts(db, "cet4", 30, now=NOW))[0]
    assert result["kind"] == "activity"
    assert not result["total"] and not result["signals"] and not result["skills"]
    assert not (await build_profile(db, "cet4", 30, now=NOW))["performances"]


async def test_script_assisted_first_attempt_never_becomes_independent(db):
    for i, viewed in enumerate([True, False]):
        db.add(
            ListeningAttempt(
                id=str(i),
                source="exam",
                passage_id=1,
                created_at=NOW - timedelta(days=35 * (1 - i)),
                payload_json="{}",
                result_json=json.dumps(
                    {
                        "level": "cet4",
                        "script_viewed": viewed,
                        "questions": [{"q_no": 1, "is_correct": True}],
                    }
                ),
            )
        )
    db.add(
        PracticeSession(user_id=1, module="listening", ended_at=NOW, meta_json='{"level":"cet4"}')
    )
    await db.commit()
    facts = await collect_facts(db, "cet4", 30, now=NOW)
    assert len(facts) == 1 and facts[0]["kind"] == "repeat"


async def test_vocabulary_boundary_manual_flags_and_delayed_feedback(db, monkeypatch):
    boundary = study_start(NOW)
    assert boundary == NOW.replace(hour=20)
    db.add(Book(id=4, code="cet4", name_zh="四级"))
    for word in (1, 2):
        db.add(
            Word(
                id=word,
                book_id=4,
                en=str(word),
                list_no=1,
                index_in_list=word,
                zh="字",
                zh_full="字",
            )
        )
    db.add_all(
        [Review(user_id=1, word_id=1, total_num=3, rate=0.33), Review(user_id=1, word_id=2, flag=2)]
    )
    for i in (-1, 0, 1):
        db.add(
            ReviewEvent(
                user_id=1, word_id=1, remembered=int(i == 1), at=boundary + timedelta(seconds=i)
            )
        )
    await db.commit()
    stats = await service.compute_stats(db, 1, "cet4")
    assert (stats["reviewed"], stats["mastered"], stats["manual_known"]) == (1, 0, 1)
    row = (await collect_facts(db, "cet4", 1, now=NOW))[0]
    assert (row["total"], row["delayed"], row["retained"]) == (2, 1, 0)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW

    monkeypatch.setattr(service, "datetime", Clock)
    days = await service.daily_activity(db, 1, 2, "cet4")
    assert [(r["date"], r["reviewed"]) for r in days] == [("2026-05-10", 1), ("2026-05-11", 2)]


async def test_essay_reassessment_speaking_only_activity_and_no_private_text(db):
    for i in range(2):
        db.add(
            WritingDiagnosis(
                id=str(i),
                level="CET-4",
                created_at=NOW - timedelta(days=i),
                snapshot_json=json.dumps(
                    {
                        "topic": "PRIVATE-TOPIC",
                        "essay": "PRIVATE-ESSAY",
                        "result": {"score": 10 + i},
                    }
                ),
            )
        )
    db.add(
        PracticeSession(
            user_id=1,
            module="speaking",
            ended_at=NOW,
            score=100,
            meta_json='{"level":"CET-4","turns":6,"title":"PRIVATE-CHAT"}',
        )
    )
    await db.commit()
    facts = await collect_facts(db, "cet4", now=NOW)
    assert len(facts) == 2 and "PRIVATE" not in json.dumps(facts)
    assert next(f for f in facts if f["module"] == "speaking")["kind"] == "activity"
    essay = next(f for f in facts if f["module"] == "writing")
    assert essay["score"] == 10 and len(essay["topic_key"]) == 24
    assert not essay["new_draft"]


async def test_same_tag_material_counts_match_old_and_new_profiles(db):
    from backend.progress.insights import build_metrics

    for mid in (1, 2):
        batch = reading("batch" + str(mid), mid, range(46, 56))
        record = json.loads(batch.result_json)
        for q in record["questions"]:
            q["ability_tags"] = ["author_attitude"] if q["q_no"] <= 50 else ["cause_effect"]
        batch.result_json = json.dumps(record)
        db.add_all([exercise(mid), batch])
    await db.commit()
    metrics, _ = build_metrics(await collect_facts(db, "cet4", 30, now=NOW), 30, NOW)
    tag = next(m for m in metrics if m["id"].endswith("tag-author_attitude"))
    profile = await build_profile(db, "cet4", 30, now=NOW)
    old = next(m for m in profile["performances"] if m["key"] == "tag:author_attitude")
    assert tag["materials"] == old["materials"] == 2 and tag["status"] == old["status"] == "limited"
    assert tag["total"] == old["total"] == 10


async def test_essay_retest_needs_unseen_topic_and_text(db):
    rows = [("t1", "essay"), ("t1", "revision"), ("t2", "essay"), ("t3", "new")]
    for index, (topic, text) in enumerate(rows):
        db.add(
            WritingDiagnosis(
                id=str(index),
                level="CET-4",
                created_at=NOW - timedelta(days=4 - index),
                snapshot_json=json.dumps({"topic": topic, "essay": text, "result": {"score": 10}}),
            )
        )
    await db.commit()
    facts = await collect_facts(db, "cet4", now=NOW)
    assert {f["attempt_id"] for f in facts if f["new_draft"]} == {"0", "3"}
