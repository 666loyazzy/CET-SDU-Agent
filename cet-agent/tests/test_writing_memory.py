"""Writing memory source boundaries and persistence, without external calls."""
import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.db.models import Base, LearningMemory, LearnerProfileSettings, WritingDiagnosis
from backend.writing import memory

ESSAY = "Yesterday I go home. My friends were happy."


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


def add_source(db, id="one", *, essay=ESSAY, topic="My day", age=1, level="CET-4", groups=None, route="stable_fusion"):
    value = {"id": id, "level": level, "topic": topic, "essay": essay,
             "result": {"route": route, "score": 9}, "groups": groups if groups is not None else {
                 "language": [{"category": "grammar", "quote": "I go home", "explanation": "检查过去时态。"}],
                 "task": [], "suggestion": []}}
    row = WritingDiagnosis(id=id, level=level, snapshot_json=json.dumps(value),
                           created_at=datetime.now(UTC) - timedelta(days=age))
    db.add(row)
    return row


def item(source="one", index=0, focus="grammar"):
    return memory.WritingMemory(source_diagnosis_id=source, evidence_index=index, focus=focus)


def extractor(monkeypatch, result=None, error=None):
    call = AsyncMock(side_effect=error) if error else AsyncMock(return_value=result or [])
    monkeypatch.setattr(memory, "extract_memories", call)
    return call


@pytest.mark.asyncio
async def test_valid_memories_persist_and_recall_without_scoring_data(db, monkeypatch):
    source = add_source(db)
    await db.commit()
    original = source.snapshot_json
    call = extractor(monkeypatch, [item()])
    context = await memory.prepare_context(db, "CET-4")
    assert context["status"] == "used"
    assert context["memories"][0]["source_diagnosis_id"] == "one"
    assert context["memories"][0]["id"].startswith("w_")
    assert context["memories"][0]["quote"] == "I go home"
    assert "待确认" in context["memories"][0]["summary"]
    sent = json.dumps(call.call_args.args)
    assert "score" not in sent and ESSAY not in sent and "source_hash" not in sent
    assert source.snapshot_json == original
    async with AsyncSession(db.bind, expire_on_commit=False) as reopened:
        assert (await memory.prepare_context(reopened, "CET-4"))["memories"] == context["memories"]
    assert call.await_count == 1


@pytest.mark.asyncio
async def test_filters_invalid_evidence_level_time_and_same_essay(db, monkeypatch):
    add_source(db, "six", level="CET-6")
    add_source(db, "old", topic="Old", age=91)
    add_source(db, "future", topic="Future", age=-1)
    add_source(db, "invalid", topic="Invalid", route="invalid")
    add_source(db, "unsupported", topic="Advice", groups={"language": [
        {"category": "grammar", "quote": "made up", "explanation": "No source"},
        {"category": "grammar", "quote": "I go", "explanation": " "}],
        "task": [{"category": "expression", "quote": "I go", "explanation": "Style"}],
        "suggestion": [{"category": "grammar", "quote": "I go", "explanation": "Style"}]})
    add_source(db)
    await db.commit()
    call = extractor(monkeypatch, [item()])
    context = await memory.prepare_context(db, "CET-4", exclude_essay=ESSAY, exclude_topic="My day")
    assert context["memories"] == []
    call.assert_not_awaited()
    context = await memory.prepare_context(db, "CET-4")
    assert [m["source_diagnosis_id"] for m in context["memories"]] == ["one"]
    assert await memory.recall(db, "CET-6") == []
    assert await memory.recall(db, "CET-4", exclude_essay="Yesterday  I go home. My friends were happy.", exclude_topic="My day") == []


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", [item("invented"), item(index=5), item(focus="coherence")])
async def test_forged_source_or_evidence_cannot_enter_memory(db, monkeypatch, invalid):
    add_source(db)
    await db.commit()
    extractor(monkeypatch, [invalid])
    assert (await memory.prepare_context(db, "CET-4"))["memories"] == []
    assert (await db.scalars(select(LearningMemory))).all() == []


@pytest.mark.asyncio
async def test_latest_review_supersedes_old_and_dismissal_survives_repeat(db, monkeypatch):
    add_source(db, "old", age=3)
    add_source(db, "new", age=2)
    await db.commit()
    call = extractor(monkeypatch, [item("new")])
    context = await memory.prepare_context(db, "CET-4")
    assert [s["source_diagnosis_id"] for s in call.call_args.args[0]] == ["new"]
    key = context["memories"][0]["id"]
    row = await db.get(LearningMemory, key)
    row.dismissed = True
    add_source(db, "newest", age=1)
    await db.commit()
    assert (await memory.prepare_context(db, "CET-4"))["memories"] == []
    assert call.await_count == 1
    assert (await db.get(LearningMemory, key)).dismissed


@pytest.mark.asyncio
async def test_new_review_without_supported_findings_invalidates_old_memory(db, monkeypatch):
    add_source(db, age=2)
    await db.commit()
    extractor(monkeypatch, [item()])
    await memory.prepare_context(db, "CET-4")
    add_source(db, "new", age=1, groups={"language": [], "task": [], "suggestion": []})
    await db.commit()
    assert await memory.recall(db, "CET-4") == []
    assert (await memory.prepare_context(db, "CET-4"))["memories"] == []


@pytest.mark.asyncio
async def test_changed_or_expired_sources_are_revalidated(db, monkeypatch):
    source = add_source(db)
    await db.commit()
    extractor(monkeypatch, [item()])
    initial = await memory.prepare_context(db, "CET-4")
    key = initial["memories"][0]["id"]
    cached = await db.get(LearningMemory, key)
    old_hash = cached.source_hash
    snapshot = json.loads(source.snapshot_json)
    snapshot["groups"]["language"][0]["explanation"] = "检查时态和上下文。"
    source.snapshot_json = json.dumps(snapshot)
    await db.commit()
    assert await memory.recall(db, "CET-4") == []
    refreshed = await memory.prepare_context(db, "CET-4")
    assert refreshed["memories"][0]["explanation"] == "检查时态和上下文。"
    assert cached.source_hash != old_hash
    source.created_at = datetime.now(UTC) - timedelta(days=91)
    await db.commit()
    assert await memory.recall(db, "CET-4") == []


@pytest.mark.asyncio
async def test_failure_falls_back_and_latest_preferences_are_explicit(db, monkeypatch):
    add_source(db)
    prefs = LearnerProfileSettings(user_id=1, settings_json=json.dumps({"target_level": "cet6", "interests": "space", "feedback_style": "concise"}))
    db.add(prefs)
    await db.commit()
    extractor(monkeypatch, error=TimeoutError("no model"))
    context = await memory.prepare_context(db, "CET-4")
    assert context["status"] == "used" and context["memories"] == []
    assert context["preferences"] == {"interests": "space", "feedback_style": "concise"}
    assert "提取失败" in context["note"]
    prefs.settings_json = "{}"
    await db.commit()
    context = await memory.prepare_context(db, "CET-4")
    assert context["status"] == "unavailable"
    monkeypatch.setattr(memory.settings, "memory_enabled", False)
    call = extractor(monkeypatch, [item()])
    assert (await memory.prepare_context(db, "CET-4"))["status"] == "unavailable"
    call.assert_not_awaited()


@pytest.mark.asyncio
async def test_batch_and_recall_are_bounded(db, monkeypatch):
    for index in range(7):
        add_source(db, str(index), topic=f"Topic {index}", age=index + 1)
    await db.commit()
    call = extractor(monkeypatch, [item(str(i)) for i in range(7)])
    context = await memory.prepare_context(db, "CET-4")
    assert len(call.call_args.args[0]) == 5
    assert len(context["memories"]) == 5
    assert {m["source_diagnosis_id"] for m in context["memories"]} == {"0", "1", "2", "3", "4"}


@pytest.mark.asyncio
async def test_real_langmem_writing_schema_with_fake_tool_call(monkeypatch):
    from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
    from langchain_core.messages import AIMessage
    import langchain_openai

    class ToolModel(FakeMessagesListChatModel):
        def bind_tools(self, tools, **kwargs):
            return self

    model = ToolModel(responses=[AIMessage(content="", tool_calls=[{
        "name": "WritingMemory", "id": "call_writing", "args": item().model_dump(),
    }])])
    monkeypatch.setattr(langchain_openai, "ChatOpenAI", lambda **kwargs: model)
    monkeypatch.setattr(memory.settings, "openai_api_key", "offline-test-token")
    monkeypatch.setattr(memory.settings, "openai_base_url", "https://api.deepseek.com/v1")
    monkeypatch.setattr(memory.settings, "openai_model", "deepseek-flash")
    assert await memory.extract_memories([{"source_diagnosis_id": "one", "evidence": [
        {"evidence_index": 0, "category": "grammar", "quote": "I go", "explanation": "Check tense"}]}]) == [item()]
