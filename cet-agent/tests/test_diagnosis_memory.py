"""Supplemental memories require live sources and never revive dismissed entries."""
import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import wrong_answer_diagnosis as api
from backend.api.memory import dismiss_diagnosis_memory, dismiss_memory
from backend.db.models import Base, LearningMemory, ReadingAttempt, WrongAnswerDiagnosis
from backend.diagnosis import memory
from backend.diagnosis.schemas import WrongAnswerContext


@pytest.fixture
async def db(monkeypatch):
    monkeypatch.setattr(memory.settings, "memory_enabled", True)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    await engine.dispose()


async def source(db, monkeypatch, *, quote="expanding bus services", age=1, user=1):
    cause = {"code": "distractor_trap", "label": "label", "confidence": .8, "basis_zh": "test basis"}
    report = {
        "module": "reading", "attempt_id": "attempt", "q_no": 46,
        "generated_by": "multi_agent", "summary_zh": "test summary", "primary_cause": cause,
        "candidate_causes": [cause], "agent_views": [{
            "agent": role, "title": role, "finding_zh": "test finding", "evidence": [quote],
            "causes": [cause], "confidence": .8, "used_model": True,
        } for role in ("evidence", "skill", "behavior", "coach")],
        "advice": [{"title": "practice", "action": "test practice", "rationale": "test rationale"}],
        "next_step_zh": "test next step",
    }
    db.add(ReadingAttempt(id="attempt", user_id=user, exercise_id=1, payload_json="{}",
                         result_json="{}", created_at=datetime.now(UTC) - timedelta(days=age)))
    row = WrongAnswerDiagnosis(module="reading", attempt_id="attempt", q_no=46,
                               data_json=json.dumps(report))
    db.add(row)
    await db.commit()
    context = WrongAnswerContext(
        module="reading", attempt_id="attempt", q_no=46, level="cet4", exercise_type="careful_reading",
        question="PRIVATE_QUESTION", user_answer="A", correct_answer="B",
        source_text="The city reduced traffic by expanding bus services.",
    )
    monkeypatch.setattr(api, "_reading_context", AsyncMock(return_value=context))
    return row


def extractor(monkeypatch, *, cause="distractor_trap", fake_id=None, error=None):
    async def extract(sources):
        if error:
            raise error
        return [memory.DiagnosisMemory(source_id=fake_id or sources[0]["source_id"], cause=cause)]
    call = AsyncMock(side_effect=extract)
    monkeypatch.setattr(memory, "extract_memories", call)
    return call


async def prepare(db, **kwargs):
    return await memory.prepare_context(db, "reading", "cet4", "careful_reading", **kwargs)


async def test_extract_source_checked_cue_dismiss_and_do_not_revive(db, monkeypatch):
    await source(db, monkeypatch)
    call = extractor(monkeypatch)
    result = await prepare(db)
    assert result["status"] == "used"
    item = result["memories"][0]
    assert item["source_attempt_id"] == "attempt" and item["q_no"] == 46
    assert "待验证" in item["summary"]
    assert "PRIVATE_QUESTION" not in json.dumps(call.call_args.args)
    assert "expanding" not in json.dumps(call.call_args.args)
    await prepare(db)
    assert call.await_count == 1
    # The original reading-memory endpoint cannot dismiss this namespace.
    with pytest.raises(HTTPException) as exc:
        await dismiss_memory(item["id"], db)
    assert exc.value.status_code == 404
    await dismiss_diagnosis_memory(item["id"], db)
    assert (await prepare(db))["memories"] == []
    assert call.await_count == 1


@pytest.mark.parametrize("kwargs", [{"quote": "invented evidence"}, {"age": 100}, {"user": 2}])
async def test_unverifiable_expired_and_other_user_sources_excluded(db, monkeypatch, kwargs):
    await source(db, monkeypatch, **kwargs)
    call = extractor(monkeypatch)
    assert (await prepare(db))["memories"] == []
    call.assert_not_awaited()


@pytest.mark.parametrize("kwargs", [{"cause": "attention"}, {"fake_id": "fabricated"}])
async def test_extractor_cannot_invent_source_or_cause(db, monkeypatch, kwargs):
    await source(db, monkeypatch)
    extractor(monkeypatch, **kwargs)
    assert (await prepare(db))["memories"] == []
    assert (await db.scalars(select(LearningMemory))).all() == []


async def test_disabled_current_attempt_and_wrong_scope_do_not_extract(db, monkeypatch):
    await source(db, monkeypatch)
    call = extractor(monkeypatch)
    assert (await prepare(db, exclude_attempt_id="attempt"))["memories"] == []
    assert (await memory.prepare_context(db, "reading", "cet6", "careful_reading"))["memories"] == []
    monkeypatch.setattr(memory.settings, "memory_enabled", False)
    assert (await prepare(db))["status"] == "unavailable"
    call.assert_not_awaited()


async def test_source_change_invalidates_and_failure_preserves_current_report(db, monkeypatch):
    row = await source(db, monkeypatch)
    extractor(monkeypatch)
    await prepare(db)
    saved = row.data_json
    extractor(monkeypatch, error=TimeoutError())
    row.data_json = saved.replace("test summary", "changed summary")
    await db.commit()
    result = await prepare(db)
    assert result["status"] == "unavailable" and result["memories"] == []
    await db.refresh(row)
    assert row.data_json == saved.replace("test summary", "changed summary")


@pytest.mark.parametrize("change", ["delete", "modify"])
async def test_source_changed_during_extraction_is_not_recalled(db, monkeypatch, change):
    row = await source(db, monkeypatch)

    async def extract(sources):
        async with async_sessionmaker(db.bind, expire_on_commit=False)() as other:
            if change == "delete":
                await other.execute(delete(WrongAnswerDiagnosis).where(WrongAnswerDiagnosis.id == row.id))
            else:
                await other.execute(update(WrongAnswerDiagnosis).where(WrongAnswerDiagnosis.id == row.id)
                                    .values(data_json=row.data_json.replace("test summary", "changed summary")))
            await other.commit()
        return [memory.DiagnosisMemory(source_id=sources[0]["source_id"], cause="distractor_trap")]

    monkeypatch.setattr(memory, "extract_memories", extract)
    assert (await prepare(db))["memories"] == []


async def test_concurrent_dismissal_wins_over_pending_refresh(db, monkeypatch):
    row = await source(db, monkeypatch)
    extractor(monkeypatch)
    first = await prepare(db)
    memory_id = first["memories"][0]["id"]
    row.data_json = row.data_json.replace("test summary", "changed summary")
    await db.commit()

    async def extract(sources):
        async with async_sessionmaker(db.bind, expire_on_commit=False)() as other:
            await dismiss_diagnosis_memory(memory_id, other)
        return [memory.DiagnosisMemory(source_id=sources[0]["source_id"], cause="distractor_trap")]

    monkeypatch.setattr(memory, "extract_memories", extract)
    assert (await prepare(db))["memories"] == []
    stored = await db.get(LearningMemory, memory_id, populate_existing=True)
    assert stored.dismissed is True
