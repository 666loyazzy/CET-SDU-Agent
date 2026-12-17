import json
from contextlib import asynccontextmanager

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import writing as api
from backend.db.models import Base
from backend.db.session import get_session
from backend.writing.diagnosis import build_diagnosis

ESSAY = {"topic": "A visit", "essay": "Yesterday I go home. It was good.",
         "level": "CET-4", "model": "deepseek-flash"}


def evidence(category="grammar", quote="Yesterday I go home.", polarity="limits"):
    return {"category": category, "quote": quote, "polarity": polarity,
            "severity": "minor", "explanation": "检查动词时态。"}


def final(route="stable_fusion"):
    return {"score": 9, "band": 8, "route": route, "summary": "评审结果",
            "model": "deepseek-flash", "evidence": [evidence()], "dimensions": {"coherence": 10}}


def test_reuse_filters_deduplicates_and_separates_advice():
    result = final()
    result["evidence"] = [evidence(), evidence(), evidence("content"),
        evidence("expression"), evidence("vocabulary"), evidence(polarity="supports"),
        evidence(quote="invented"), evidence(quote=" ")]
    diagnosis = build_diagnosis("one", ESSAY, result)
    assert [len(diagnosis["groups"][k]) for k in ("language", "task", "suggestion")] == [1, 1, 2]
    assert diagnosis["rejected_evidence_count"] == 2
    assert diagnosis["groups"]["language"][0]["status"] == "needs_review"
    assert diagnosis["result"] == result
    assert diagnosis["essay"] == ESSAY["essay"]


@pytest.fixture
async def client(monkeypatch):
    monkeypatch.setattr(api.settings, "openai_api_key", "offline-test-token")
    monkeypatch.setattr(api.settings, "openai_base_url", "https://api.deepseek.com/v1")
    monkeypatch.setattr(api.settings, "openai_model", "deepseek-flash")
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(api, "async_session_factory", sessions)
    monkeypatch.setattr(api, "DeepSeekWritingRunner", lambda **kwargs: None)
    app = FastAPI()
    app.include_router(api.router, prefix="/api")
    async def db():
        async with sessions() as session:
            yield session
    app.dependency_overrides[get_session] = db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    await engine.dispose()


def fake_graph(monkeypatch, route="stable_fusion"):
    class Graph:
        async def astream(self, *args, **kwargs):
            early = final(route)
            early["dimensions"] = None
            yield {"fuse": {"final_result": early}}
            yield {"score_dimensions": {"final_result": final(route)}}
    monkeypatch.setattr(api, "build_writing_graph", lambda runner: Graph())


def frames(response):
    return [(block.splitlines()[0][7:], json.loads(block.splitlines()[1][6:]))
            for block in response.text.strip().split("\n\n")]


@pytest.mark.asyncio
async def test_stream_saves_only_final_snapshot_and_history(client, monkeypatch):
    fake_graph(monkeypatch)
    response = await client.post("/api/writing/review-stream", json=ESSAY)
    events = frames(response)
    diagnosis = next(data for event, data in events if event == "diagnosis")
    assert diagnosis["saved"]
    assert events[-1][0] == "done"
    history = (await client.get("/api/writing/diagnoses")).json()
    assert len(history) == 1
    detail = (await client.get(f"/api/writing/diagnoses/{history[0]['id']}")).json()
    assert detail == diagnosis
    assert detail["result"]["dimensions"] == {"coherence": 10}
    assert (await client.get("/api/writing/diagnoses?level=CET-6")).json() == []
    assert (await client.get("/api/writing/diagnoses?limit=101")).status_code == 422
    assert (await client.get("/api/writing/diagnoses/missing")).status_code == 404


@pytest.mark.asyncio
async def test_invalid_essay_does_not_create_diagnosis(client, monkeypatch):
    fake_graph(monkeypatch, "invalid")
    events = frames(await client.post("/api/writing/review-stream", json=ESSAY))
    assert not any(event == "diagnosis" for event, _ in events)
    assert events[-1][0] == "done"
    assert (await client.get("/api/writing/diagnoses")).json() == []


@pytest.mark.asyncio
async def test_save_failure_is_visible_without_losing_review(client, monkeypatch):
    fake_graph(monkeypatch)
    @asynccontextmanager
    async def broken():
        raise RuntimeError("database unavailable")
        yield
    monkeypatch.setattr(api, "async_session_factory", broken)
    events = frames(await client.post("/api/writing/review-stream", json=ESSAY))
    diagnosis = next(data for event, data in events if event == "diagnosis")
    assert not diagnosis["saved"] and diagnosis["groups"]["language"]
    assert events[-1][0] == "done"
