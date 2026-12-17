"""End-to-end checks of the public API with a controllable UTC clock and no providers."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import timed_exam as api
from backend.db.models import Base, TimedExamPaper, TimedExamSession
from backend.db.session import get_session
from backend.timed_exam import papers, service

BASE = "/timed-exams"
PAPER = "cet4_2026-06-1"


def fixture_content():
    pages = []
    for index, label in enumerate(("news", "conversation", "passage"), 1):
        pages.append({
            "id": index, "section": label, "section_label": label, "index_in_section": 1,
            "questions": [{"q_no": index, "answer": "B", "stem": "Private listening",
                           "explanation_zh": "private explanation", "evidence": "private evidence"}],
        })
    return {
        "writing": {"prompt": "Write a letter"},
        "listening": {
            "recording": {"file": "track.mp3", "bytes": 4, "section_offsets": [40, 75]},
            "passages": pages,
        },
        "reading": {"sections": [{
            "id": "a", "type": "banked_cloze", "title": "Read", "instruction": "Choose",
            "content": {"passages": [{"text": "Private reading"}]},
            "questions": [{"q_no": 26, "stem": "Choose", "answer": "B"}],
        }]},
        "translation": {"instruction": "Translate", "prompt": "翻译原文"},
    }


@pytest.fixture
async def desk(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    now = [datetime(2026, 12, 16, 1, tzinfo=UTC)]
    monkeypatch.setattr(api, "utcnow", lambda: now[0])
    monkeypatch.setattr(service, "utcnow", lambda: now[0])
    monkeypatch.setattr(papers, "audio_dir", lambda: tmp_path)
    monkeypatch.setattr(papers, "measure_audio", lambda _: 120.2)
    monkeypatch.setattr(api, "claim_candidate", AsyncMock(side_effect=AssertionError("AI pool")))
    (tmp_path / "track.mp3").write_bytes(b"data")
    async with sessions() as session:
        session.add(TimedExamPaper(
            id=PAPER, exam_year=2026, exam_month=6, set_no=1, level="cet4",
            content_json=json.dumps(fixture_content()), sources_json="[]",
        ))
        await session.commit()

    async def db():
        async with sessions() as session:
            yield session

    app = FastAPI()
    app.include_router(api.router)
    app.dependency_overrides[get_session] = db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://exam") as client:
        yield client, sessions, now
    await engine.dispose()


async def start(client):
    ready = (await client.post(BASE, json={"level": "cet4", "source": "real", "paper_id": PAPER})).json()
    assert ready["source"] == "real" and ready["status"] == "ready"
    assert not {"audio_manifest", "listening", "reading", "writing"}.intersection(ready)
    path = BASE + "/" + ready["id"]
    assert (await client.get(path + "/audio/1")).status_code == 409
    # Client duration hints are not authoritative.
    writing = (await client.post(path + "/start", json={"audio_durations": []})).json()
    assert writing["phase"] == "writing"
    assert "Private" not in json.dumps(writing) and "translation_preview" not in writing
    assert writing["listening_core_seconds"] == 60 + 121 + 80
    assert writing["total_seconds"] == 1800 + 261 + 30 + 4200
    assert (await client.get(path + "/audio/1")).status_code == 409
    return path


@pytest.mark.asyncio
async def test_paper_catalog_is_level_scoped_and_never_falls_back_to_ai(desk):
    client, _, _ = desk
    four = await client.get(BASE + "/papers?level=cet4")
    assert len(four.json()) == 1 and four.json()[0]["available"]
    assert "Private" not in four.text and "track.mp3" not in four.text
    assert (await client.get(BASE + "/papers?level=cet6")).json() == []
    for level, paper_id, status in [("cet6", PAPER, 404), ("cet4", None, 422)]:
        response = await client.post(BASE, json={"source": "real", "level": level, "paper_id": paper_id})
        assert response.status_code == status


@pytest.mark.asyncio
async def test_early_submission_locks_latest_draft_and_preserves_seventy_minutes(desk):
    client, sessions, now = desk
    path = await start(client)
    assert (await client.get(path + "/review")).status_code == 409
    now[0] += timedelta(seconds=500.125)
    draft, submitted = await asyncio.gather(
        client.patch(path + "/answers", json={"writing": "old"}),
        client.post(path + "/submit-writing", json={"writing": "my final draft"}),
    )
    assert draft.status_code in (200, 409)
    view = submitted.json()
    assert view["writing_submitted_at"] == now[0].isoformat()
    assert view["phase"] == "listening" and "writing" not in view
    assert datetime.fromisoformat(view["ends_at"]) == now[0] + timedelta(seconds=261+30+4200)
    assert all(s["preview_only"] for s in view["reading_preview"])
    assert view["translation_preview"]["preview_only"] and "reading" not in view
    assert "private explanation" not in submitted.text and "track.mp3" not in submitted.text
    assert "answer" not in view["reading_preview"][0]["questions"][0]
    schedule = view["listening"]["schedule"]
    assert [s["audio_start_offset"] for s in schedule] == [60, 140, 215]
    assert [s["audio_offset"] for s in schedule] == [0, 40, 75]
    assert (await client.get(path + "/audio/1")).content == b"data"
    for patch in [{"writing": "again"}, {"reading": {"26": "B"}}, {"translation": "test"}]:
        assert (await client.patch(path + "/answers", json=patch)).status_code == 409
    assert (await client.post(path + "/submit-writing", json={"writing": "again"})).status_code == 409
    assert (await client.post(path + "/focus", json={"target": "26"})).status_code == 409
    async with sessions() as session:
        row = await session.get(TimedExamSession, path.split("/")[-1])
        assert json.loads(row.response_json)["writing"] == "my final draft"
    assert (await client.patch(path + "/answers", json={"listening": {"1": "B"}})).is_success
    now[0] += timedelta(seconds=261)
    transition = (await client.get(path)).json()
    assert transition["phase"] == "transition"
    assert datetime.fromisoformat(transition["transition_ends_at"]) == now[0] + timedelta(seconds=30)
    assert (await client.get(path + "/audio/1")).status_code == 409
    assert (await client.patch(path + "/answers", json={"listening": {"1": "A"}})).status_code == 409
    now[0] += timedelta(seconds=4.2)
    reading = (await client.post(path + "/enter-reading")).json()
    assert datetime.fromisoformat(reading["ends_at"]) == now[0] + timedelta(seconds=4200)
    assert reading["reading"]["clock"]["spent_ms"] == {}
    for seconds, focus in [(21, "27"), (73, "translation"), (12, "26")]:
        now[0] += timedelta(seconds=seconds)
        assert (await client.post(path + "/focus", json={"target": focus})).is_success
    reloaded = (await client.get(path)).json()
    clock = reloaded["reading"]["clock"]
    assert clock["focus"] == "26"
    assert clock["spent_ms"] == {"26": 21000, "27": 73000, "translation": 12000}
    assert reloaded["ends_at"] == reading["ends_at"]
    assert (await client.patch(path + "/answers", json={"reading": {"26": "B"}})).is_success
    now[0] = datetime.fromisoformat(reading["ends_at"])
    result = (await client.get(path)).json()
    assert result["phase"] == "completed" and "reading" not in result
    assert result["result"]["writing_word_count"] == 3
    assert result["result"]["listening"]["correct"] == result["result"]["reading"]["correct"] == 1
    assert "reading_clock" not in result["result"]
    recap = (await client.get(path + "/review")).json()
    assert recap["writing"]["answer"] == "my final draft"
    assert recap["translation"]["spent_ms"] == 12000
    assert recap["parts"][-1]["questions"][0]["spent_ms"] == 4115000
    assert recap["parts"][0]["questions"][0]["explanation"] == "private explanation"
    assert (await client.get(path + "/audio/1")).content == b"data"
    assert (await client.patch(path + "/answers", json={"reading": {"26": "D"}})).status_code == 409


@pytest.mark.asyncio
async def test_timeout_rejects_late_edit_and_refresh_catches_up_with_all_transitions(desk):
    client, _, now = desk
    path = await start(client)
    await client.patch(path + "/answers", json={"writing": "saved"})
    now[0] += timedelta(seconds=1800)
    assert (await client.post(path + "/submit-writing", json={"writing": "late edit"})).status_code == 409
    assert (await client.get(path)).json()["writing_submitted_at"] == now[0].isoformat()
    now[0] += timedelta(seconds=261+30+720)
    reading = (await client.get(path)).json()
    assert reading["phase"] == "reading"
    assert datetime.fromisoformat(reading["ends_at"]) == now[0] + timedelta(seconds=3480)
    assert (await client.post(path + "/focus", json={"target": "25"})).status_code == 422
    assert (await client.patch(path + "/answers", json={"translation": "Translated"})).is_success
    now[0] += timedelta(seconds=3480)
    assert (await client.get(path)).json()["result"]["writing_word_count"] == 1
