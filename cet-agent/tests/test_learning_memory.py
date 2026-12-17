"""Memory provenance and persistence, with no external model calls."""
import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend import learning_memory as memory
from backend.api.memory import router
from backend.db.models import (
    Base, LearningMemory, LearnerProfileSettings, ReadingAttempt, ReadingDiagnosis,
)
from backend.db.session import get_session


@pytest.fixture
async def db(monkeypatch):
    monkeypatch.setattr(memory.settings, "memory_enabled", True)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


def add_source(db, id="one", material=1, *, age=1, level="cet4", kind="careful_reading",
               cause="evidence_helped", revealed=True, stage="completed", user=1):
    db.add(ReadingAttempt(
        id=id, user_id=user, exercise_id=material, payload_json="{}",
        result_json=json.dumps({"level": level, "exercise_type": kind, "source": "ai",
                                "questions": [{"answer": "PRIVATE_ANSWER", "is_correct": False}]}),
        created_at=datetime.now(UTC) - timedelta(days=age),
    ))
    db.add(ReadingDiagnosis(attempt_id=id, data_json=json.dumps({
        "stage": stage, "revealed": revealed, "cause": cause,
        "answer": "PRIVATE_ANSWER", "evidence": "PRIVATE_PASSAGE",
    })))


def item(id="one", cause="evidence_helped", focus="information_location"):
    return memory.ReadingMemory(source_attempt_id=id, cause=cause, focus=focus)


def extractor(monkeypatch, result=None, *, error=None):
    fake = AsyncMock(side_effect=error) if error else AsyncMock(return_value=result or [])
    monkeypatch.setattr(memory, "extract_memories", fake)
    return fake


@pytest.mark.asyncio
async def test_extract_persist_recall_and_keep_source_records(db, monkeypatch):
    add_source(db)
    await db.commit()
    original = (await db.get(ReadingAttempt, "one")).result_json
    call = extractor(monkeypatch, [item()])
    result = await memory.prepare_context(db, "cet4", "careful_reading")
    assert result["status"] == "used"
    assert result["memories"][0]["source_attempt_id"] == "one"
    assert "重复作答" in result["memories"][0]["summary"]
    sent = json.dumps(call.call_args.args)
    assert "PRIVATE_ANSWER" not in sent and "PRIVATE_PASSAGE" not in sent
    assert "source_hash" not in sent
    assert (await db.get(ReadingAttempt, "one")).result_json == original
    # A new session represents a new request/process lifetime, not an in-memory cache.
    async with AsyncSession(db.bind, expire_on_commit=False) as reopened:
        second = await memory.prepare_context(reopened, "cet4", "careful_reading")
        assert second["memories"] == result["memories"]
    assert call.await_count == 1


@pytest.mark.asyncio
async def test_first_ever_attempt_and_source_filters(db, monkeypatch):
    add_source(db, "old", 1, age=100)
    add_source(db, "repeat", 1)
    add_source(db, "hidden", 2, revealed=False)
    add_source(db, "unfinished", 3, stage="interpret")
    add_source(db, "skipped", 4, cause="skipped")
    add_source(db, "six", 5, level="cet6")
    add_source(db, "matching", 6, kind="paragraph_matching")
    add_source(db, "other-user", 7, user=2)
    add_source(db, "future", 8, age=-2)
    add_source(db, "valid", 9)
    await db.commit()
    call = extractor(monkeypatch, [item("valid")])
    result = await memory.prepare_context(db, "cet4", "careful_reading")
    assert [m["id"] for m in result["memories"]] == ["valid"]
    assert [s["source_attempt_id"] for s in call.call_args.args[0]] == ["valid"]
    assert await memory.recall(db, "cet6", "careful_reading") == []
    assert await memory.recall(db, "cet4", "paragraph_matching") == []


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", [
    item("invented"), item(cause="unresolved"), item(focus="vocabulary_in_context"),
])
async def test_model_cannot_invent_source_cause_or_unsupported_focus(db, monkeypatch, invalid):
    add_source(db)
    await db.commit()
    extractor(monkeypatch, [invalid])
    result = await memory.prepare_context(db, "cet4", "careful_reading")
    assert result["memories"] == [] and result["status"] == "empty"
    assert (await db.scalars(select(LearningMemory))).all() == []


@pytest.mark.asyncio
async def test_extraction_failure_degrades_and_retries_later(db, monkeypatch):
    add_source(db)
    await db.commit()
    extractor(monkeypatch, error=TimeoutError("simulated service timeout"))
    result = await memory.prepare_context(db, "cet4", "careful_reading")
    assert result["status"] == "unavailable" and result["memories"] == []
    assert "回退普通生成" in result["note"]
    extractor(monkeypatch, [item()])
    assert (await memory.prepare_context(db, "cet4", "careful_reading"))["status"] == "used"


@pytest.mark.asyncio
async def test_expired_or_changed_sources_are_not_recalled(db, monkeypatch):
    add_source(db)
    await db.commit()
    extractor(monkeypatch, [item()])
    await memory.prepare_context(db, "cet4", "careful_reading")
    diagnosis = await db.get(ReadingDiagnosis, "one")
    original = diagnosis.data_json
    diagnosis.data_json = json.dumps({"cause": "unresolved", "revealed": True, "stage": "completed"})
    await db.commit()
    assert await memory.recall(db, "cet4", "careful_reading") == []
    diagnosis.data_json = original
    attempt = await db.get(ReadingAttempt, "one")
    attempt.created_at = datetime.now(UTC) - timedelta(days=91)
    await db.commit()
    assert await memory.recall(db, "cet4", "careful_reading") == []


@pytest.mark.asyncio
async def test_changed_source_can_refresh_memory_in_same_session(db, monkeypatch):
    add_source(db)
    await db.commit()
    extractor(monkeypatch, [item()])
    await memory.prepare_context(db, "cet4", "careful_reading")
    cached = await db.get(LearningMemory, "one")
    old_hash = cached.source_hash
    diagnosis = await db.get(ReadingDiagnosis, "one")
    diagnosis.data_json = json.dumps({"cause": "unresolved", "revealed": True, "stage": "completed"})
    await db.commit()
    extractor(monkeypatch, [item(cause="unresolved", focus="context_logic")])
    result = await memory.prepare_context(db, "cet4", "careful_reading")
    assert result["status"] == "used"
    assert result["memories"][0]["focus"] == "context_logic"
    assert "仍未答对" in result["memories"][0]["summary"]
    assert cached.source_hash != old_hash


@pytest.mark.asyncio
async def test_latest_preferences_are_read_without_changing_requested_level(db, monkeypatch):
    prefs = LearnerProfileSettings(user_id=1, settings_json=json.dumps({
        "target_level": "cet6", "interests": "space", "feedback_style": "concise", "daily_minutes": 30,
    }))
    db.add(prefs)
    await db.commit()
    call = extractor(monkeypatch)
    result = await memory.prepare_context(db, "cet4", "careful_reading")
    assert result["preferences"] == {"interests": "space", "feedback_style": "concise"}
    prefs.settings_json = json.dumps({"interests": "campus", "feedback_style": "detailed"})
    await db.commit()
    next_result = await memory.prepare_context(db, "cet4", "careful_reading")
    assert next_result["preferences"]["interests"] == "campus"
    assert next_result["status"] == "used"
    call.assert_not_awaited()


@pytest.mark.asyncio
async def test_disabled_memory_never_calls_extractor(db, monkeypatch):
    add_source(db)
    await db.commit()
    monkeypatch.setattr(memory.settings, "memory_enabled", False)
    call = extractor(monkeypatch)
    result = await memory.prepare_context(db, "cet4", "careful_reading")
    assert result["status"] == "unavailable" and result["memories"] == []
    call.assert_not_awaited()


@pytest.mark.asyncio
async def test_list_and_dismiss_are_persisted_without_reextraction(db, monkeypatch):
    add_source(db)
    await db.commit()
    call = extractor(monkeypatch, [item()])
    await memory.prepare_context(db, "cet4", "careful_reading")
    app = FastAPI()
    app.include_router(router, prefix="/api")
    async def dependency():
        yield db
    app.dependency_overrides[get_session] = dependency
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        url = "/api/memory/reading?level=cet4&exercise_type=careful_reading"
        assert len((await client.get(url)).json()["items"]) == 1
        assert (await client.delete("/api/memory/reading/one")).status_code == 204
        assert (await client.get(url)).json()["items"] == []
        assert (await client.delete("/api/memory/reading/missing")).status_code == 404
        assert (await client.get(url.replace("cet4", "invalid"))).status_code == 422
    async with AsyncSession(db.bind, expire_on_commit=False) as reopened:
        assert (await memory.prepare_context(reopened, "cet4", "careful_reading"))["memories"] == []
    assert call.await_count == 1
    assert await db.get(ReadingDiagnosis, "one") is not None


@pytest.mark.asyncio
async def test_real_langmem_extractor_with_fake_tool_calling_model(monkeypatch):
    from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
    from langchain_core.messages import AIMessage
    import langchain_openai

    class ToolModel(FakeMessagesListChatModel):
        def bind_tools(self, tools, **kwargs):
            return self

    model = ToolModel(responses=[AIMessage(content="", tool_calls=[{
        "name": "ReadingMemory", "id": "call_memory", "args": item().model_dump(),
    }])])
    factory_calls = []
    def factory(**kwargs):
        factory_calls.append(kwargs)
        return model
    monkeypatch.setattr(langchain_openai, "ChatOpenAI", factory)
    monkeypatch.setattr(memory.settings, "openai_api_key", "")
    monkeypatch.setattr(memory.settings, "memory_api_key", "test-key")
    monkeypatch.setattr(memory.settings, "memory_base_url", "https://memory-test.invalid/v1")
    monkeypatch.setattr(memory.settings, "memory_model", "test-tool-model")
    result = await memory.extract_memories([{
        "source_attempt_id": "one", "cause": "evidence_helped",
        "allowed_focus": ["information_location", "paraphrase"],
        "summary": "A source-backed observation, not a proven weakness.",
    }])
    assert result == [item()]
    assert factory_calls[0]["model"] == "test-tool-model"
    assert factory_calls[0]["max_retries"] == 0
