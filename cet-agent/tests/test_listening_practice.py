import json

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api.listening import router as content_router
from backend.api.listening_practice import router
from backend.api.listening_coach import router as coach_router
from backend.api.listening_evidence import router as evidence_router
from backend.db.models import (
    Base, User, Book, Word, Review, ReviewEvent, PracticeSession, ListeningAttempt,
    ListeningPassage, ListeningQuestion, GeneratedListeningPassage,
    GeneratedListeningQuestion,
)
from backend.db.session import get_session


@pytest_asyncio.fixture
async def api(tmp_path):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.execute(text("PRAGMA foreign_keys=ON"))
        await conn.run_sync(Base.metadata.create_all)
        # Verify startup is safe to repeat with existing data/tables.
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    real_audio = tmp_path / "real.mp3"
    ai_audio = tmp_path / "ai.mp3"
    real_audio.write_bytes(b"real audio")
    ai_audio.write_bytes(b"generated audio")
    async with sessions() as session:
        session.add(User(id=1))
        session.add(Book(id=1, code="cet4", name_zh="CET4", total_words=1))
        await session.flush()
        session.add(Word(id=1, book_id=1, list_no=1, index_in_list=1,
                         en="research", zh="research meaning", zh_full="research meaning"))
        session.add(ListeningPassage(
            id=1, level="cet4", exam_year=2025, exam_month=6, set_no=1,
            section="news", index_in_section=1, transcript="Research helps people.",
            audio_path=str(real_audio),
        ))
        session.add(GeneratedListeningPassage(
            id=1, level="cet4", section="news", index_in_section=1,
            transcript="Research helps people.", model_name="test", audio_path=str(ai_audio),
            analysis_json=json.dumps([{"q_no": 1, "evidence": "Research helps people."}]),
        ))
        await session.flush()
        options = json.dumps(dict(A="One", B="Two", C="Three", D="Four"))
        session.add_all([
            ListeningQuestion(passage_id=1, q_no=1, stem="Question?", options_json=options, answer="B"),
            ListeningQuestion(passage_id=1, q_no=2, stem="Unknown?", options_json=options, answer=None),
            GeneratedListeningQuestion(passage_id=1, q_no=1, stem="Question?", options_json=options, answer="A"),
        ])
        await session.commit()
    app = FastAPI()
    app.include_router(content_router, prefix="/api")
    app.include_router(router, prefix="/api")
    app.include_router(coach_router, prefix="/api")
    app.include_router(evidence_router, prefix="/api")

    async def db():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        yield client, sessions
    await engine.dispose()


def submission(source="exam", identity="attempt-0001"):
    return dict(id=identity, source=source, passage_id=1, duration_ms=3500,
                answers={"1": "B", "2": "A"} if source == "exam" else {"1": "B"})


@pytest.mark.asyncio
async def test_server_grading_idempotence_and_history(api):
    client, sessions = api
    request = submission()
    first = await client.post("/api/listening/attempts", json=request)
    assert first.status_code == 200
    result = first.json()
    assert (result["correct"], result["graded"], result["total"], result["score"]) == (1, 1, 2, 100)
    assert result["questions"][1]["is_correct"] is None
    again = await client.post("/api/listening/attempts", json=request)
    assert again.json() == result
    conflict = await client.post("/api/listening/attempts", json={**request, "duration_ms": 5})
    assert conflict.status_code == 409
    records = (await client.get("/api/listening/attempts?source=exam&passage_id=1")).json()
    assert records == [result]
    async with sessions() as session:
        assert await session.scalar(select(func.count()).select_from(ListeningAttempt)) == 1
        assert await session.scalar(select(func.count()).select_from(PracticeSession)) == 1


@pytest.mark.asyncio
async def test_sources_with_same_id_are_isolated_and_answers_hidden(api):
    client, _ = api
    exam = (await client.get("/api/listening/passage/1")).json()
    ai = (await client.get("/api/listening/generated")).json()[0]
    assert all(q["answer"] is None for q in exam["questions"] + ai["questions"])
    assert ai["analysis"] is None
    assert (await client.get("/api/listening/audio/1?source=exam")).content == b"real audio"
    assert (await client.get("/api/listening/audio/1?source=ai")).content == b"generated audio"
    result = (await client.post("/api/listening/attempts", json=submission("ai"))).json()
    assert result["questions"][0]["answer"] is None
    assert result["revealed"] is False
    revealed = (await client.post("/api/listening/attempts/attempt-0001/reveal", json={})).json()
    assert revealed["questions"][0]["answer"] == "A"
    assert result["score"] == 0
    assert (await client.get("/api/listening/attempts?source=exam&passage_id=1")).json() == []


@pytest.mark.asyncio
async def test_invalid_and_incomplete_submissions_do_not_persist(api):
    client, sessions = api
    request = submission()
    for data in [
        {**request, "answers": {"1": "B"}},
        {**request, "answers": {"1": "B", "2": "A", "3": "D"}},
        {**request, "answers": {"1": "Z", "2": "A"}},
        {**request, "duration_ms": -1},
    ]:
        assert (await client.post("/api/listening/attempts", json=data)).status_code == 422
    assert (await client.post("/api/listening/attempts", json={**request, "passage_id": 99})).status_code == 404
    async with sessions() as session:
        assert await session.scalar(select(func.count()).select_from(ListeningAttempt)) == 0


@pytest.mark.asyncio
async def test_saved_word_review_sync_and_schedule(api):
    client, sessions = api
    payload = dict(source="exam", passage_id=1, word="Research", sentence="Research helps people.")
    saved = await client.post("/api/listening/saved-words", json=payload)
    assert saved.status_code == 200
    item = saved.json()
    assert item["word_id"] == 1
    assert not item["already_saved"]
    assert (await client.post("/api/listening/saved-words", json=payload)).json()["already_saved"]
    async with sessions() as session:
        # Saving does not falsely count as a failed review.
        assert await session.scalar(select(func.count()).select_from(ReviewEvent)) == 0
    assert len((await client.get("/api/listening/saved-words?level=cet4&due_only=true")).json()) == 1
    reviewed = await client.post(f"/api/listening/saved-words/{item['id']}/review", json={"remembered": False})
    assert reviewed.json()["stage"] == 1
    assert (await client.get("/api/listening/saved-words?level=cet4&due_only=true")).json() == []
    async with sessions() as session:
        review = await session.scalar(select(Review).where(Review.word_id == 1))
        assert review.history == "0"
        assert await session.scalar(select(func.count()).select_from(ReviewEvent)) == 1


@pytest.mark.asyncio
async def test_unknown_word_requires_meaning_and_valid_source(api):
    client, _ = api
    payload = dict(source="exam", passage_id=1, word="people", sentence="Research helps people.")
    assert (await client.post("/api/listening/saved-words", json=payload)).status_code == 422
    response = await client.post("/api/listening/saved-words", json={**payload, "meaning": "persons"})
    assert response.status_code == 200 and response.json()["word_id"] is None
    assert (await client.post("/api/listening/saved-words", json={**payload, "word": "fake", "meaning": "x"})).status_code == 422
    assert (await client.post("/api/listening/saved-words", json={**payload, "sentence": "Unrelated."})).status_code == 422


async def wrong_attempt(client, identity="coach-test-001", **extra):
    response = await client.post("/api/listening/attempts", json={**submission("ai", identity), **extra})
    assert response.status_code == 200
    return response.json()

async def coach(client, identity="coach-test-001"):
    response = await client.get(f"/api/listening/attempts/{identity}/coach")
    assert response.status_code == 200
    return response.json()

async def coach_action(client, state, action, **kwargs):
    return await client.post(f"/api/listening/attempts/{state['attempt_id']}/coach/step",
                             json={"version": state["version"], "action": action, **kwargs})

@pytest.mark.asyncio
async def test_coaching_withholds_answers_in_submission_history_and_state(api):
    client, _ = api
    result = await wrong_attempt(client)
    assert not result["revealed"] and result["analysis"] is None
    assert result["questions"][0]["answer"] is None
    history = (await client.get("/api/listening/attempts?source=ai&passage_id=1")).json()
    assert history[0]["questions"][0]["answer"] is None
    state = await coach(client)
    assert state["stage"] == "offered" and state["transcript"] is None
    assert "answer" not in state["question"]
    started = await coach_action(client, state, "start")
    assert started.status_code == 200
    resumed = await coach(client)
    assert resumed["stage"] == "audio_retry"
    assert (await coach_action(client, state, "start")).status_code == 409
    assert (await coach_action(client, resumed, "answer_audio", answer="A")).status_code == 422
    skip = await client.post("/api/listening/attempts/coach-test-001/reveal", json={})
    assert skip.json()["revealed"] and skip.json()["questions"][0]["answer"] == "A"
    assert (await coach(client))["cause"] == "skipped"
    assert (await coach_action(client, resumed, "answer_audio", answer="A", audio_played=True)).status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("audio_answer,text_answer,unknown,cause", [
    ("A", None, [], "replay_helped"),
    ("B", "A", [], "audio_text_gap"),
    ("B", "B", ["research"], "vocabulary"),
    ("B", "B", [], "comprehension"),
])
async def test_diagnostic_branches_keep_observations_without_confidence(api, audio_answer, text_answer, unknown, cause):
    client, _ = api
    await wrong_attempt(client)
    state = (await coach_action(client, await coach(client), "start")).json()
    state = (await coach_action(client, state, "answer_audio", answer=audio_answer, audio_played=True)).json()
    if text_answer:
        assert state["stage"] == "text_retry" and state["transcript"] == "Research helps people."
        assert "answer" not in state["question"]
        invalid = await coach_action(client, state, "answer_text", answer=text_answer, unknown_words=["invented"])
        assert invalid.status_code == 422
        state = (await coach_action(client, state, "answer_text", answer=text_answer, unknown_words=unknown)).json()
    assert state["stage"] == "completed" and state["cause"] == cause
    assert "confidence" not in state
    assert state["trace"]
    assert not state["revealed"]
    result = await client.post("/api/listening/attempts/coach-test-001/reveal", json={})
    assert result.json()["questions"][0]["answer"] == "A"


@pytest.mark.asyncio
async def test_assisted_or_repeated_material_does_not_create_fresh_diagnosis(api):
    client, _ = api
    result = await wrong_attempt(client, script_viewed=True)
    assert result["revealed"]
    state = await coach(client)
    assert state["stage"] == "completed" and state["cause"] == "assisted"
    repeated = await wrong_attempt(client, identity="coach-repeat-002")
    assert repeated["revealed"]
    assert (await coach(client, "coach-repeat-002"))["cause"] == "assisted"


def training_pack():
    return {
        "focus": "辨别转折后的关键信息",
        "training": {"transcript": "Anna planned to take the bus, but she walked to school instead.",
                     "stem": "How did Anna get to school?",
                     "options": {"A": "By bus", "B": "On foot", "C": "By train", "D": "By car"},
                     "answer": "B", "evidence": "she walked to school instead.",
                     "explanation": "转折后的 walked 表示步行，计划乘车并不是实际做法。"},
        "transfer": {"transcript": "Tom wanted to buy a red coat. However, he chose a blue jacket.",
                     "stem": "What did Tom finally buy?",
                     "options": {"A": "A red coat", "B": "A red jacket", "C": "A blue jacket", "D": "A blue coat"},
                     "answer": "C", "evidence": "he chose a blue jacket.",
                     "explanation": "最终选择的是蓝色夹克，红色外套只是原来的打算。"},
    }


@pytest.mark.asyncio
async def test_training_failure_retry_and_transfer_are_persisted_and_graded(api, monkeypatch):
    from backend.api import listening_coach
    client, sessions = api
    await wrong_attempt(client)
    await client.post("/api/listening/attempts/coach-test-001/reveal", json={})
    state = await coach(client)
    path = "/api/listening/attempts/coach-test-001/coach/training"

    async def unavailable(*args):
        raise ValueError("offline")
    monkeypatch.setattr(listening_coach, "generate_training", unavailable)
    assert (await client.post(path, json={"version": state["version"]})).status_code == 502
    assert (await coach(client))["stage"] == "completed"
    calls = 0
    async def generated(*args):
        nonlocal calls
        calls += 1
        return training_pack()
    monkeypatch.setattr(listening_coach, "generate_training", generated)
    state = (await client.post(path, json={"version": state["version"]})).json()
    assert state["stage"] == "training" and "answer" not in state["task"]
    await client.post(path, json={"version": state["version"]})
    assert calls == 1
    wrong_order = await coach_action(client, state, "transfer_answer", answer="C", audio_played=True)
    assert wrong_order.status_code == 409
    state = (await coach_action(client, state, "training_answer", answer="B", audio_played=True, play_count=1)).json()
    assert state["stage"] == "transfer"
    assert state["training_result"]["is_correct"] and "answer" not in state["task"]
    state = (await coach_action(client, state, "transfer_answer", answer="A", script_viewed=True)).json()
    assert state["stage"] == "done" and not state["transfer_result"]["is_correct"]
    assert state["transfer_result"]["script_viewed"]
    assert (await coach(client))["transfer_result"] == state["transfer_result"]
    async with sessions() as session:
        assert await session.scalar(select(func.count()).select_from(PracticeSession)) == 1


@pytest.mark.asyncio
async def test_evidence_requires_reveal_and_reuses_exact_quote(api):
    client, _ = api
    await client.post("/api/listening/attempts", json=submission("ai"))
    url = "/api/listening/attempts/attempt-0001/questions/1/evidence"
    assert (await client.post(url)).status_code == 409
    await client.post("/api/listening/attempts/attempt-0001/reveal", json={})
    response = await client.post(url)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["origin"] == "existing_analysis"
    assert data["spans"] == [{"sentence_id": 1, "text": "Research helps people.", "start": 0, "end": 22, "audio": {"kind": "speech"}}]


@pytest.mark.asyncio
async def test_exam_evidence_cached_and_no_key_rejected(api, monkeypatch):
    client, _ = api
    calls = []
    async def locate(transcript, question, segments):
        calls.append(question)
        return {"sentence_ids": [1], "reason": "Test reason", "origin": "generated"}
    monkeypatch.setattr("backend.api.listening_evidence.locate_with_model", locate)
    await client.post("/api/listening/attempts", json=submission())
    base = "/api/listening/attempts/attempt-0001/questions/"
    first = await client.post(base + "1/evidence")
    assert first.status_code == 200, first.text
    assert (await client.post(base + "1/evidence")).json() == first.json()
    assert len(calls) == 1
    assert (await client.post(base + "2/evidence")).status_code == 422
