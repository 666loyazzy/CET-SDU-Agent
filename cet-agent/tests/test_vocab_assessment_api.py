import copy
import hashlib
import json

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import chat as chat_module
from backend.api.vocab_assessment import router as assessment_router
from backend.api.vocab_data import router as vocab_router
from backend.db.models import Base, Book, Review, User, Word
from backend.db.session import get_session
from backend.vocab import assessment as a


@pytest.fixture
async def api(tmp_path, monkeypatch):
    real = a.load_catalog("cet4")
    catalog = {
        "items": copy.deepcopy(real["items"][:60]),
        "domain": {**real["domain"], "size": 60, "catalog_total": 60, "excluded": 0},
    }
    monkeypatch.setattr(a, "database_path", lambda: tmp_path / "assessment.sqlite3")
    monkeypatch.setattr(a, "load_catalog", lambda book: catalog)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        session.add_all(
            [
                User(id=1, name="legacy-shared"),
                Book(id=1, code="cet4", name_zh="四级", total_words=60),
            ]
        )
        await session.flush()
        for index, item in enumerate(catalog["items"]):
            session.add(
                Word(
                    book_id=1,
                    list_no=1,
                    index_in_list=index,
                    en=item["en"],
                    zh=item["zh"],
                    zh_full=item["zh_full"],
                )
            )
        await session.commit()
    app = FastAPI()
    app.include_router(assessment_router, prefix="/api")
    app.include_router(vocab_router, prefix="/api")
    app.include_router(chat_module.router, prefix="/api")

    async def db():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = db
    captured = []

    class LocalModel:
        async def stream(self, *, messages, system):
            captured.append(system)
            yield "local-test"

    monkeypatch.setattr(chat_module, "get_llm_client", lambda: LocalModel())
    transport = httpx.ASGITransport(app=app)
    async with (
        httpx.AsyncClient(transport=transport, base_url="http://test") as first,
        httpx.AsyncClient(transport=transport, base_url="http://test") as second,
    ):
        yield first, second, sessions, captured
    await engine.dispose()


def owner_of(client):
    return hashlib.sha256(client.cookies["cet-pronunciation-session"].encode()).hexdigest()


async def completed(client):
    response = await client.post(
        "/api/vocab-assessment/start", json={"book": "cet4", "request_id": "api-test-001"}
    )
    assert response.status_code == 200
    state = response.json()
    owner = owner_of(client)
    while state["status"] != "completed":
        with a.database() as db:
            saved = a._load(db, owner, state["id"])
        q = saved["questions"][len(saved["answers"])]
        response = await client.post(
            f"/api/vocab-assessment/{state['id']}/answer",
            json={"question_id": q["id"], "option_id": q["correct_id"]},
        )
        assert response.status_code == 200, response.text
        state = response.json()
    return state


@pytest.mark.asyncio
async def test_api_hides_answers_isolates_owner_and_keeps_exact_retry_response(api):
    first, second, _, _ = api
    state = (
        await first.post(
            "/api/vocab-assessment/start", json={"book": "cet4", "request_id": "request-001"}
        )
    ).json()
    assert "correct_id" not in json.dumps(state)
    assert (await second.get(f"/api/vocab-assessment/{state['id']}")).status_code == 404
    assert (
        await second.post(
            f"/api/vocab-assessment/{state['id']}/answer",
            json={"question_id": state["question"]["id"], "option_id": None},
        )
    ).status_code == 404
    body = {"question_id": state["question"]["id"], "option_id": None}
    path = f"/api/vocab-assessment/{state['id']}/answer"
    response = await first.post(path, json=body)
    assert response.headers["cache-control"] == "private, no-store"
    assert (await first.post(path, json=body)).json() == response.json()
    assert (
        await first.post(path, json={**body, "option_id": state["question"]["options"][0]["id"]})
    ).status_code == 409
    assert (
        await first.post(
            "/api/vocab-assessment/start",
            json={"book": "cet4", "request_id": "request-002"},
            headers={"Origin": "https://other.example"},
        )
    ).status_code == 403


@pytest.mark.asyncio
async def test_verified_filter_is_live_owner_private_reversible_and_does_not_bulk_mark_reviews(api):
    first, second, sessions, _ = api
    result = await completed(first)
    known = set(result["result"]["verified_words"])
    assert len(known) == 6
    words = (await first.get("/api/vocab/list/cet4/1")).json()["words"]
    assert len(words) == 54 and not known.intersection(w["en"] for w in words)
    assert len((await second.get("/api/vocab/list/cet4/1")).json()["words"]) == 60
    for flag in (False, True):
        response = await first.patch(
            "/api/vocab-assessment/memory?book=cet4", json={"skip_verified": flag}
        )
        assert response.status_code == 200
        assert len((await first.get("/api/vocab/list/cet4/1")).json()["words"]) == (
            54 if flag else 60
        )
    async with sessions() as session:
        assert await session.scalar(select(func.count(Review.id))) == 0
    assert (await first.get("/api/vocab/stats?book=cet4")).json()["mastered"] == 0
    assert (await second.get("/api/vocab-assessment/memory?book=cet4")).json()[
        "latest_estimate"
    ] is None


@pytest.mark.asyncio
async def test_every_chat_mode_receives_only_current_owner_summary_and_respects_disable(api):
    first, second, _, captured = api
    done = await completed(first)
    for mode in ("intro", "writing", "translation", "reading", "listening", "study_plan", "vocab"):
        response = await first.post(
            "/api/chat",
            json={
                "messages": [{"role": "user", "content": "练习"}],
                "mode": mode,
                "level": "CET-4",
            },
        )
        assert response.status_code == 200, response.text
        context = json.loads(
            captured[-1].split("<runtime-context>\n")[-1].split("\n</runtime-context>")[0]
        )
        summary = context["memory"]["vocabulary_assessment"]
        assert summary["latest_estimate"]["assessment_id"] == done["id"]
        assert summary["verified_count"] == 6
    response = await second.post(
        "/api/chat", json={"messages": [{"role": "user", "content": "练习"}], "mode": "writing"}
    )
    assert response.status_code == 200
    assert second.cookies.get("cet-pronunciation-session")
    assert done["id"] not in captured[-1]
    await first.patch("/api/vocab-assessment/memory?book=cet4", json={"enabled": False})
    await first.post(
        "/api/chat", json={"messages": [{"role": "user", "content": "练习"}], "mode": "reading"}
    )
    assert done["id"] not in captured[-1]
    assert len((await first.get("/api/vocab/list/cet4/1")).json()["words"]) == 60
