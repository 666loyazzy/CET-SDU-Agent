import hashlib
from collections import Counter

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import phrase_practice as api
from backend.db.migrate import apply_migrations
from backend.db.models import Base, PhrasePracticeState
from backend.db.session import get_session
from backend.vocab.phrase_practice import DAY, Card, PhrasePractice, PracticeState, Recall, load_phrases


@pytest.mark.parametrize("book", ["cet4", "cet6"])
def test_catalog_and_personalized_first_round(book):
    phrases = tuple(phrase for phrase in load_phrases() if phrase.book == book)
    assert Counter(item.category for item in phrases) == {"usage": 15, "writing": 15, "daily": 10}
    first_prompts = set()
    for index in range(12):
        practice = PhrasePractice(f"learner_{index}", PracticeState(), phrases, 100)
        practice.resume("all")
        first_prompts.add(practice.current.phrase_id)
        for _ in range(7):
            practice.act("next", practice.current.id, None)
        assert Counter(practice.phrases[card.phrase_id].category for card in practice.state.history) == {
            "usage": 3, "writing": 3, "daily": 2,
        }
    assert len(first_prompts) > 5


@pytest.mark.parametrize("action", ["reveal", "check"])
def test_assisted_cards_wait_for_three_different_prompts_and_independent_recall(action):
    phrases = load_phrases()
    state = PracticeState()
    practice = PhrasePractice("learner_a", state, phrases, 100)
    practice.resume("all")
    first = practice.current
    expected = practice.phrases[first.phrase_id].english.split()
    practice.act(action, first.id, ["wrong"] * len(expected) if action == "check" else None)
    practice.act("check", first.id, expected)
    assert first.complete and first.assisted
    first_key = first.phrase_id
    assert state.recall[first_key].level == 0
    assert state.recall[first_key].lapses == 1
    intervening = set()
    for _ in range(3):
        practice.act("next", practice.current.id, None)
        assert practice.current.phrase_id != first_key
        intervening.add(practice.current.phrase_id)
    assert len(intervening) == 3
    practice.act("next", practice.current.id, None)
    retry = practice.current
    assert retry.phrase_id == first_key and retry.reason == "retry" and retry.id != first.id
    assert retry.answers == [] and not retry.revealed
    practice.act("check", retry.id, expected)
    assert retry.complete and not retry.assisted
    assert not state.recall[first_key].needs_retry
    assert state.recall[first_key].due_at == 100 + DAY


def test_reopening_prioritizes_due_cards_and_repeated_independent_recall_extends_spacing():
    bank = load_phrases()
    phrase = bank[0]
    other = bank[1]
    state = PracticeState(
        recall={phrase.id: Recall(level=1, due_at=100)},
        history=[Card(id="current", phrase_id=other.id, reason="new", opened_at=10)],
    )
    practice = PhrasePractice("learner_a", state, bank, 100)
    practice.resume("all")
    assert practice.current.phrase_id == phrase.id and practice.current.reason == "due"
    practice.act("check", practice.current.id, phrase.english.split())
    assert state.recall[phrase.id].level == 2
    assert state.recall[phrase.id].due_at == 100 + 2 * DAY
    practice.resume("all")
    assert practice.current.phrase_id != phrase.id


@pytest.fixture
async def clients(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'practice.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all, tables=[PhrasePracticeState.__table__])
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    app = FastAPI()
    app.include_router(api.router, prefix="/api")

    async def database():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = database
    transport = httpx.ASGITransport(app=app)
    async with (
        httpx.AsyncClient(transport=transport, base_url="http://test") as first,
        httpx.AsyncClient(transport=transport, base_url="http://test") as second,
    ):
        yield first, second, engine
    await engine.dispose()


BASE = "/api/phrase-practice"


async def call(client, action, snapshot=None, **kwargs):
    body = {"action": action, **kwargs}
    if snapshot:
        body.setdefault("book", snapshot["book"])
        body.update(revision=snapshot["revision"], attempt_id=(snapshot["question"] or {}).get("id"))
    return await client.post(f"{BASE}/exercise", json=body)


@pytest.mark.asyncio
async def test_browsers_start_directly_restore_own_memory_and_reject_stale_attempts(clients):
    first, second, _ = clients
    for route, method in [("account", "GET"), ("account/login", "POST"), ("account/register", "POST"), ("account/logout", "POST")]:
        assert (await first.request(method, f"{BASE}/{route}")).status_code == 404
    for client in (first, second):
        response = await call(client, "start")
        assert response.status_code == 200, response.text
        assert "HttpOnly" in response.headers["set-cookie"]
        assert "SameSite=strict" in response.headers["set-cookie"]
        assert response.headers["cache-control"] == "private, no-store"

    token = first.cookies[api.COOKIE]
    assert token != second.cookies[api.COOKIE]
    a = (await call(first, "start")).json()
    b = (await call(second, "start")).json()
    assert a["question"]["reference"] is None
    assert a["question"]["id"] != b["question"]["id"]
    assert (await call(second, "reveal", a)).status_code == 409
    revealed = (await call(first, "reveal", a)).json()
    assert revealed["question"]["reference"] and revealed["retry_count"] == 1
    assert (await call(first, "next", a)).status_code == 409
    assert (await call(second, "start")).json()["retry_count"] == 0
    resumed = (await call(first, "start")).json()
    assert first.cookies[api.COOKIE] == token
    assert resumed["retry_count"] == 1
    assert resumed["question"]["id"] != a["question"]["id"]
    assert resumed["question"]["reference"] is None
    assert (await first.post(f"{BASE}/exercise", json={"action": "start", "user_id": 2})).status_code == 422
    assert (await first.post(f"{BASE}/exercise", json={"action": "start"}, headers={"Origin": "https://other.example"})).status_code == 403


@pytest.mark.asyncio
async def test_book_switch_uses_distinct_prompts_and_restores_only_that_book(clients):
    client, _, _ = clients
    prompts = {book: {item.chinese for item in load_phrases() if item.book == book} for book in ("cet4", "cet6")}
    four = (await call(client, "start", book="cet4", scope="daily")).json()
    assert four["book"] == "cet4" and four["question"]["chinese"] in prompts["cet4"]
    assert four["question"]["category"] == "daily"
    assert (await call(client, "reveal", four)).json()["retry_count"] == 1

    six = (await call(client, "start", book="cet6")).json()
    assert six["book"] == "cet6" and six["question"]["chinese"] in prompts["cet6"]
    assert six["question"]["chinese"] != four["question"]["chinese"]
    assert six["scope"] == "all" and six["retry_count"] == 0
    assert (await call(client, "reveal", four, book="cet6")).status_code == 409

    resumed = (await call(client, "start", book="cet4")).json()
    assert resumed["scope"] == "daily" and resumed["retry_count"] == 1
    assert resumed["question"]["chinese"] != four["question"]["chinese"]
    assert (await call(client, "start", book="cet6")).json() == six


@pytest.mark.asyncio
async def test_valid_legacy_cookie_resumes_progress_and_migration_keeps_newer_work(clients):
    first, second, engine = clients
    token, expired_token = "a" * 43, "b" * 43
    first.cookies.set(api.COOKIE, token)
    second.cookies.set(api.COOKIE, expired_token)
    key = load_phrases()[0].id
    state = PracticeState(recall={key: Recall(due_at=0, level=3)})
    async with engine.begin() as connection:
        await connection.execute(text("""
            CREATE TABLE phrase_practice_states (user_id INTEGER, book TEXT, revision INTEGER, data_json TEXT)
        """))
        await connection.execute(text("""
            CREATE TABLE phrase_login_sessions (token_hash TEXT, user_id INTEGER, expires_at INTEGER)
        """))
        await connection.execute(text("INSERT INTO phrase_practice_states VALUES (1, 'cet6', 7, :data)"),
                                 {"data": state.model_dump_json()})
        await connection.execute(text("INSERT INTO phrase_login_sessions VALUES (:token_hash, 1, :expires_at)"), [
            {"token_hash": hashlib.sha256(token.encode()).hexdigest(), "expires_at": 4_102_444_800},
            {"token_hash": hashlib.sha256(expired_token.encode()).hexdigest(), "expires_at": 0},
        ])

    await apply_migrations(engine)
    opened = (await call(first, "start", book="cet6")).json()
    assert opened["stable_count"] == 1
    assert opened["question"]["reason"] == "due"
    assert (await call(second, "start", book="cet6")).json()["stable_count"] == 0
    revealed = (await call(first, "reveal", opened)).json()
    assert revealed["retry_count"] == 1
    await apply_migrations(engine)
    resumed = (await call(first, "start", book="cet6")).json()
    assert resumed["retry_count"] == 1 and resumed["revision"] >= revealed["revision"]
