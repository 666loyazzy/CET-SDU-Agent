import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.db.models import Base, ReadingExercise, ReadingQuestion, TimedExamSession
from backend.timed_exam.pool import claim_candidate, pool_status
from backend.timed_exam.service import (
    READING_SECONDS,
    WRITING_SECONDS,
    advance_exam,
    build_listening_schedule,
    serialize_exam,
    _build_reading_paper,
)


def _passage(passage_id: int, section: str, count: int) -> dict:
    return {
        "id": passage_id,
        "section": section,
        "questions": [
            {"q_no": index, "answer": "A", "stem": "Question", "options": {}}
            for index in range(1, count + 1)
        ],
    }


def test_listening_schedule_uses_real_audio_and_only_category_breaks():
    passages = [
        _passage(1, "news", 2),
        _passage(2, "news", 3),
        _passage(3, "conversation", 4),
    ]
    schedule, total = build_listening_schedule(
        passages, {1: 30.2, 2: 40.0, 3: 50.1}
    )

    assert schedule[0]["audio_start_offset"] == 60
    assert schedule[0]["audio_end_offset"] == 91
    assert schedule[0]["answer_end_offset"] == 111
    # Same category: no 40-second pause.
    assert schedule[0]["category_break_end_offset"] == 111
    # The 40-second pause appears only after the final news item.
    assert schedule[1]["category_break_end_offset"] - schedule[1]["answer_end_offset"] == 40
    assert schedule[2]["category_break_end_offset"] == total


def test_schedule_rejects_missing_audio_duration():
    with pytest.raises(ValueError, match="invalid audio duration"):
        build_listening_schedule([_passage(1, "news", 2)], {})


def _exam(started: datetime) -> TimedExamSession:
    content = {
        "writing": {"prompt": "Secret writing prompt"},
        "listening": {
            "passages": [
                {
                    **_passage(1, "news", 2),
                    "section_label": "短篇新闻",
                    "index_in_section": 1,
                    "audio_url": "/audio",
                }
            ]
        },
        "reading": {"sections": []},
        "translation": {"instruction": "Translate", "prompt": "Secret translation"},
    }
    return TimedExamSession(
        id="test-exam",
        user_id=1,
        level="cet4",
        status="running",
        phase="writing",
        content_json=json.dumps(content),
        response_json=json.dumps(
            {"writing": "draft", "listening": {}, "reading": {}, "translation": ""}
        ),
        result_json=json.dumps({"listening_schedule": []}),
        started_at=started,
        listening_core_seconds=300,
        total_seconds=WRITING_SECONDS + 300 + 30 + READING_SECONDS,
    )


@pytest.mark.asyncio
async def test_hard_deadlines_lock_old_sections_and_keep_reading_at_70_minutes():
    started = datetime(2026, 1, 1, tzinfo=UTC)
    exam = _exam(started)

    await advance_exam(None, exam, started + timedelta(seconds=WRITING_SECONDS + 1))  # type: ignore[arg-type]
    assert exam.phase == "listening"
    assert exam.writing_submitted_at == started + timedelta(seconds=WRITING_SECONDS)
    listening_view = serialize_exam(exam, started + timedelta(seconds=WRITING_SECONDS + 1))
    assert "writing" not in listening_view
    assert "Secret writing prompt" not in json.dumps(listening_view)

    listening_end = started + timedelta(seconds=WRITING_SECONDS + 300)
    await advance_exam(None, exam, listening_end + timedelta(seconds=1))  # type: ignore[arg-type]
    assert exam.phase == "transition"
    transition_view = serialize_exam(exam, listening_end + timedelta(seconds=1))
    assert "listening" not in transition_view

    reading_start = listening_end + timedelta(seconds=30)
    await advance_exam(None, exam, reading_start + timedelta(seconds=1))  # type: ignore[arg-type]
    assert exam.phase == "reading"
    assert exam.reading_started_at == reading_start
    assert exam.total_seconds == WRITING_SECONDS + 300 + 30 + READING_SECONDS

    await advance_exam(None, exam, reading_start + timedelta(seconds=READING_SECONDS - 1))  # type: ignore[arg-type]
    assert exam.phase == "reading"
    await advance_exam(None, exam, reading_start + timedelta(seconds=READING_SECONDS))  # type: ignore[arg-type]
    assert exam.phase == "completed"
    completed_view = serialize_exam(
        exam, reading_start + timedelta(seconds=READING_SECONDS)
    )
    assert completed_view["result"] == {
        "listening": {"correct": 0, "total": 2},
        "reading": {"correct": 0, "total": 0},
        "writing_word_count": 1,
        "translation_word_count": 0,
        "note": "作文与翻译已保存，主观题暂不自动评分。",
    }


@pytest.mark.asyncio
async def test_completion_replaces_schedule_with_scores_and_is_idempotent():
    started = datetime(2026, 1, 1, tzinfo=UTC)
    exam = _exam(started)
    exam.response_json = json.dumps({
        "writing": "my essay", "listening": {"1": "a", "2": "B"},
        "reading": {}, "translation": "my translation",
    })
    completed = started + timedelta(seconds=exam.total_seconds)

    await advance_exam(None, exam, completed)
    result = serialize_exam(exam, completed)["result"]
    assert result["listening"] == {"correct": 1, "total": 2}
    assert result["reading"] == {"correct": 0, "total": 0}
    assert result["writing_word_count"] == 2
    assert result["translation_word_count"] == 2
    assert "listening_schedule" not in json.loads(exam.result_json)

    saved_result = exam.result_json
    await advance_exam(None, exam, completed + timedelta(seconds=1))
    assert exam.result_json == saved_result


@pytest.mark.asyncio
async def test_complete_paper_pool_claim_is_instant_and_resets_attempt_state(monkeypatch):
    monkeypatch.setattr("backend.timed_exam.pool.schedule_refill", lambda level: None)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        candidate = TimedExamSession(
            id="ready-candidate",
            user_id=1,
            level="cet4",
            status="pool_ready",
            phase="ready",
            content_json=json.dumps({"listening": {"passages": []}}),
            response_json=json.dumps(
                {"writing": "old", "listening": {"1": "A"}, "reading": {}, "translation": ""}
            ),
            result_json=json.dumps({"old": True}),
        )
        session.add(candidate)
        await session.commit()

        before = await pool_status(session)
        assert before["levels"]["cet4"]["has_candidate"] is True
        claimed = await claim_candidate(session, level="cet4")
        assert claimed is not None
        assert claimed.id == "ready-candidate"
        assert claimed.status == "ready"
        assert claimed.result_json is None
        assert json.loads(claimed.response_json) == {
            "writing": "",
            "listening": {},
            "reading": {},
            "translation": "",
        }
        after = await pool_status(session)
        assert after["levels"]["cet4"]["has_candidate"] is False
    await engine.dispose()


@pytest.mark.asyncio
async def test_timed_exam_combines_two_independent_careful_reading_units():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        for exercise_type in ("banked_cloze", "paragraph_matching"):
            exercise = ReadingExercise(
                source="ai", level="cet4", exercise_type=exercise_type,
                title=exercise_type, instruction="Read.", is_original=True,
                pool_hidden=False,
                content_json=json.dumps({"passages": [{"label": "A", "text": "Text"}]}),
            )
            session.add(exercise)
            await session.flush()
            start = 26 if exercise_type == "banked_cloze" else 36
            for q_no in range(start, start + 10):
                session.add(ReadingQuestion(
                    exercise_id=exercise.id, q_no=q_no, passage_index=1,
                    stem=f"Question {q_no}", answer=chr(65 + q_no - start),
                    explanation_zh="解析内容。", evidence="Text",
                    ability_tags_json='["detail"]',
                ))
        for unit in (1, 2):
            exercise = ReadingExercise(
                source="ai", level="cet4", exercise_type="careful_reading",
                title=f"Independent {unit}", instruction="Read.", is_original=True,
                pool_hidden=False,
                content_json=json.dumps({"passages": [{
                    "label": "Passage One", "title": f"Topic {unit}",
                    "text": f"Different passage {unit}",
                }]}),
            )
            session.add(exercise)
            await session.flush()
            for q_no in range(46, 51):
                session.add(ReadingQuestion(
                    exercise_id=exercise.id, q_no=q_no, passage_index=1,
                    stem="Question?", options_json='{"A":"One","B":"Two","C":"Three","D":"Four"}',
                    answer="A", explanation_zh="解析内容。", evidence="Different",
                    ability_tags_json='["detail"]',
                ))
        await session.commit()

        sections = await _build_reading_paper(session, "cet4")
        careful = next(section for section in sections if section["type"] == "careful_reading")
        assert len(careful["content"]["passages"]) == 2
        assert len(careful["questions"]) == 10
        assert [question["q_no"] for question in careful["questions"]] == list(range(46, 56))
        assert {passage["title"] for passage in careful["content"]["passages"]} == {"Topic 1", "Topic 2"}
    await engine.dispose()


@pytest.mark.asyncio
async def test_clearing_a_reading_answer_keeps_other_answers_and_translation():
    from unittest.mock import AsyncMock

    from backend.api.timed_exam import AnswerPatch, save_answers

    paper = _exam(datetime.now(UTC) - timedelta(seconds=WRITING_SECONDS + 360))
    paper.response_json = json.dumps({
        "writing": "locked", "listening": {}, "reading": {"26": "D", "27": "A"}, "translation": "",
    })
    db = AsyncMock()
    db.get.return_value = paper
    await save_answers(paper.id, AnswerPatch(reading={"26": ""}, translation="Draft"), db)
    data = json.loads(paper.response_json)
    assert data["reading"] == {"27": "A"}
    assert data["translation"] == "Draft"
    assert data["writing"] == "locked"


@pytest.mark.asyncio
async def test_stale_local_worker_does_not_block_manual_retry(monkeypatch):
    monkeypatch.setattr("backend.timed_exam.pool._queued", set())
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        session.add(TimedExamSession(id="interrupted", user_id=1, level="cet6",
                                    status="pool_building", phase="ready", response_json="{}"))
        await session.commit()
        row = (await pool_status(session))["levels"]["cet6"]
        assert row["status"] == "empty" and "中断" in row["last_error"]
        monkeypatch.setattr("backend.timed_exam.pool._queued", {"cet6"})
        row = (await pool_status(session))["levels"]["cet6"]
        assert row["status"] == "building" and not row["last_error"]
    await engine.dispose()
