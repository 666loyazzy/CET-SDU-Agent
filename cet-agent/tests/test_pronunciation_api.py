import json
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.api import pronunciation as speaking


@pytest.fixture
def clients(tmp_path, monkeypatch):
    monkeypatch.setattr(speaking.settings, "data_dir", tmp_path)
    monkeypatch.setattr(speaking.settings, "pronunciation_api_key", "")
    monkeypatch.setattr(speaking.settings, "writing_api_key", "")
    monkeypatch.setattr(speaking.settings, "openai_api_key", "")
    monkeypatch.setattr(speaking.settings, "judge_openai_api_key", "")
    monkeypatch.setattr(speaking.settings, "pronunciation_base_url", "https://api.deepseek.com")
    monkeypatch.setattr(speaking.settings, "writing_base_url", "https://api.deepseek.com")
    monkeypatch.setattr(speaking.settings, "writing_model", "deepseek-flash")
    monkeypatch.setattr(speaking.settings, "memory_enabled", True)
    app = FastAPI()
    app.include_router(speaking.router, prefix="/api")
    speaking.initialize()
    with TestClient(app) as a, TestClient(app) as b:
        a.get("/api/pronunciation/catalog")
        b.get("/api/pronunciation/catalog")
        yield a, b


@pytest.fixture
def measured(monkeypatch):
    async def measure(data, exercise_id, options, on_trace=None):
        trace = [{"id": "audio.decode", "status": "running", "started_at": 1}]
        if on_trace:
            on_trace(trace)
        trace[0].update(status="completed", finished_at=2)
        return {
            "version": "test-1",
            "exercise_id": exercise_id,
            "algorithm": {
                "pitch_floor": options.get("pitch_floor", 60),
                "pitch_ceiling": options.get("pitch_ceiling", 600),
            },
            "chart": {"time_s": [0.1, 0.2], "f0_hz": [100, None]},
            "trace": trace,
            "quality": {"warnings": []},
            "metrics": [],
            "findings": [
                {
                    "issue_code": "word_stress",
                    "state": "adjust",
                    "evidence": "Test measured evidence.",
                    "suggestion": "Read and compare.",
                }
            ],
        }

    monkeypatch.setattr(speaking, "measure", measure)


def submit(client, **fields):
    return client.post(
        "/api/pronunciation/analyses",
        data={
            "exercise_id": "present-noun",
            "read_confirmed": "true",
            "reference_id": "none",
            **fields,
        },
        files={"file": ("sample.wav", b"fixed fixture audio", "audio/wav")},
    )


def test_private_history_audio_reference_coach_and_delete(clients, measured):
    a, b = clients
    a.put("/api/pronunciation/memory", json={"enabled": True})
    response = submit(a)
    assert response.status_code == 202
    practice_id = response.json()["id"]
    detail = a.get(f"/api/pronunciation/practices/{practice_id}").json()
    assert detail["status"] == "completed"
    assert detail["trace"][-1]["id"] == "memory.update"
    assert all(step["status"] == "completed" for step in detail["trace"])
    assert a.get(detail["audio_url"]).content == b"fixed fixture audio"
    assert b.get("/api/pronunciation/practices").json() == []
    assert b.get(f"/api/pronunciation/practices/{practice_id}").status_code == 404
    assert b.get(detail["audio_url"]).status_code == 404
    assert b.post(f"/api/pronunciation/practices/{practice_id}/reference").status_code == 404
    assert b.delete(f"/api/pronunciation/practices/{practice_id}").status_code == 404
    coached = a.post(f"/api/pronunciation/practices/{practice_id}/coach-stream", json={})
    assert "event: result" in coached.text and "coach.save" in coached.text
    assert a.get(f"/api/pronunciation/practices/{practice_id}/coaching").json()[0]["source"] == "local"
    assert b.get(f"/api/pronunciation/practices/{practice_id}/coaching").status_code == 404
    assert a.get("/api/pronunciation/memory").json()["patterns"]["word_stress"] == 1
    assert a.delete(f"/api/pronunciation/practices/{practice_id}").status_code == 204
    assert a.get("/api/pronunciation/memory").json()["facts"] == []
    assert not list(speaking.root().glob("*.audio"))


def test_memory_disable_and_clear_do_not_delete_history(clients, measured):
    a, _ = clients
    a.put("/api/pronunciation/memory", json={"enabled": True})
    submit(a)
    assert len(a.get("/api/pronunciation/memory").json()["facts"]) == 1
    assert a.put("/api/pronunciation/memory", json={"enabled": False}).json()["facts"] == []
    submit(a)
    a.put("/api/pronunciation/memory", json={"enabled": True})
    assert len(a.get("/api/pronunciation/memory").json()["facts"]) == 1
    assert a.put("/api/pronunciation/memory", json={"clear": True}).json()["facts"] == []
    assert len(a.get("/api/pronunciation/practices").json()) == 2


def test_memory_requires_opt_in_and_global_switch(clients, measured, monkeypatch):
    a, _ = clients
    assert a.get("/api/pronunciation/memory").json()["enabled"] is False
    submit(a)
    a.put("/api/pronunciation/memory", json={"enabled": True, "goal": "Target"})
    assert a.get("/api/pronunciation/memory").json()["facts"] == []
    submit(a)
    assert len(a.get("/api/pronunciation/memory").json()["facts"]) == 1
    monkeypatch.setattr(speaking.settings, "memory_enabled", False)
    hidden = a.get("/api/pronunciation/memory").json()
    assert hidden["enabled"] is False and hidden["available"] is False
    assert hidden["facts"] == [] and hidden["goal"] == ""
    assert a.put("/api/pronunciation/memory", json={"enabled": True}).status_code == 409
    submit(a)
    cleared = a.put("/api/pronunciation/memory", json={"clear": True})
    assert cleared.status_code == 200
    monkeypatch.setattr(speaking.settings, "memory_enabled", True)
    assert a.get("/api/pronunciation/memory").json()["facts"] == []
    assert a.get("/api/pronunciation/memory").json()["goal"] == ""
    assert len(a.get("/api/pronunciation/practices").json()) == 3


def stream_result(response):
    for block in response.text.split("\n\n"):
        if block.startswith("event: result\n"):
            return json.loads(block.split("data: ", 1)[1])
    raise AssertionError("Missing stream result")


def test_general_multiturn_chat_goal_and_conversation_ownership(clients):
    a, b = clients
    assert (
        a.put("/api/pronunciation/memory", json={"goal": "练清楚句子重音"}).json()["goal"]
        == "练清楚句子重音"
    )
    assert b.get("/api/pronunciation/memory").json()["goal"] == ""
    first = stream_result(
        a.post(
            "/api/pronunciation/coach-stream",
            json={"exercise_id": "focus-blue", "question": "这句话怎么读？"},
        )
    )
    key = first["conversation_id"]
    assert first["validation"] == "local" and first["report"]["focus"] == "general"
    second = stream_result(
        a.post(
            "/api/pronunciation/coach-stream",
            json={
                "exercise_id": "focus-blue",
                "question": "下一遍怎样练？",
                "conversation_id": key,
            },
        )
    )
    assert second["conversation_id"] == key
    chat = a.get(f"/api/pronunciation/conversations/{key}").json()
    assert len(chat["messages"]) == 2 and "owner" not in chat
    assert b.get("/api/pronunciation/conversations").json() == []
    assert b.get(f"/api/pronunciation/conversations/{key}").status_code == 404
    assert b.delete(f"/api/pronunciation/conversations/{key}").status_code == 404
    assert (
        a.post(
            "/api/pronunciation/coach-stream",
            json={"exercise_id": "present-noun", "conversation_id": key},
        ).status_code
        == 422
    )
    assert a.delete(f"/api/pronunciation/conversations/{key}").status_code == 204
    assert a.get("/api/pronunciation/conversations").json() == []
    assert a.get("/api/pronunciation/lessons").status_code == 404


def test_chat_delete_does_not_delete_recording_or_grade(clients, measured):
    a, _ = clients
    practice_id = submit(a).json()["id"]
    reply = a.post(f"/api/pronunciation/practices/{practice_id}/coach", json={}).json()
    key = reply["conversation_id"]
    assert a.delete(f"/api/pronunciation/conversations/{key}").status_code == 204
    detail = a.get(f"/api/pronunciation/practices/{practice_id}").json()
    assert detail["status"] == "completed" and detail["result"]["score"]["total"] is None
    assert a.get(detail["audio_url"]).status_code == 200
    assert a.get(f"/api/pronunciation/practices/{practice_id}/coaching").json() == []


@pytest.mark.parametrize("globally_enabled", [True, False])
def test_model_receives_prior_turns_but_not_disabled_goal(clients, monkeypatch, globally_enabled):
    from types import SimpleNamespace

    a, _ = clients
    seen = []

    class Client:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=self)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def create(self, **kwargs):
            seen.append(kwargs)
            payload = {
                "focus": "general",
                "summary": "Listen to the current target.",
                "evidence_ids": [],
                "steps": ["Use the reference as a model.", "Record one complete attempt."],
            }
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
            )

    monkeypatch.setattr(speaking, "AsyncOpenAI", Client)
    monkeypatch.setattr(speaking.settings, "pronunciation_api_key", "offline-fixture-token")
    a.put("/api/pronunciation/memory", json={"goal": "PRIVATE_LEARNING_GOAL", "enabled": False})
    first = stream_result(
        a.post("/api/pronunciation/coach-stream", json={"question": "previous turn question"})
    )
    monkeypatch.setattr(speaking.settings, "memory_enabled", globally_enabled)
    second = stream_result(
        a.post(
            "/api/pronunciation/coach-stream",
            json={"question": "follow-up question", "conversation_id": first["conversation_id"]},
        )
    )
    assert second["validation"] == "validated"
    assert any(message["content"] == "previous turn question" for message in seen[1]["messages"]) is globally_enabled
    assert any(message["role"] == "assistant" for message in seen[1]["messages"]) is globally_enabled
    assert "PRIVATE_LEARNING_GOAL" not in json.dumps(seen)
    assert seen[1]["response_format"] == {"type": "json_object"}


def test_reference_ownership_exercise_and_parameter_guards(clients, measured):
    a, b = clients
    first = submit(a).json()["id"]
    assert a.post(f"/api/pronunciation/practices/{first}/reference").status_code == 200
    second = submit(a, reference_id=first).json()["id"]
    assert a.get(f"/api/pronunciation/practices/{second}").json()["status"] == "completed"
    for client, fields in [
        (b, {"reference_id": first}),
        (a, {"reference_id": first, "exercise_id": "record-noun"}),
        (a, {"reference_id": first, "pitch_floor": "80"}),
    ]:
        wrong = submit(client, **fields).json()["id"]
        assert client.get(f"/api/pronunciation/practices/{wrong}").json()["status"] == "failed"


def test_validation_and_csrf(clients):
    a, _ = clients
    assert submit(a, exercise_id="unknown").status_code == 404
    assert submit(a, read_confirmed="false").status_code == 422
    assert submit(a, start_s="0").status_code == 422
    assert submit(a, pitch_floor="nan").status_code == 422
    assert (
        a.post("/api/pronunciation/analyses", headers={"origin": "https://other.example"}).status_code
        == 403
    )


def test_failure_keeps_real_trace_and_original_audio(clients, monkeypatch):
    a, _ = clients

    async def fail(data, exercise_id, options, on_trace=None):
        on_trace([{"id": "audio.quality", "status": "running", "started_at": 1}])
        raise HTTPException(422, "Recording is silent.")

    monkeypatch.setattr(speaking, "measure", fail)
    practice_id = submit(a).json()["id"]
    result = a.get(f"/api/pronunciation/practices/{practice_id}").json()
    assert result["status"] == "failed" and result["trace"][0]["status"] == "failed"
    assert result["result"] is None
    assert a.get(result["audio_url"]).status_code == 200


def test_restart_marks_interrupted_jobs_and_cleans_expired_audio(clients):
    a, _ = clients
    with speaking.database() as db:
        for key, created in [("expired", 0), ("unfinished", 9999999999)]:
            db.execute(
                "INSERT INTO practices(id,owner,exercise,created,status,media_type) VALUES(?,?,?,?,?,?)",
                (key, "test", "present-noun", created, "processing", "audio/wav"),
            )
            (speaking.root() / f"{key}.audio").write_bytes(b"fixture")
    speaking.initialize()
    with speaking.database() as db:
        assert (
            db.execute("SELECT status FROM practices WHERE id=?", ("unfinished",)).fetchone()[0]
            == "failed"
        )
        assert db.execute("SELECT * FROM practices WHERE id=?", ("expired",)).fetchone() is None
    assert not (speaking.root() / "expired.audio").exists()


@pytest.mark.parametrize("mode", ["success", "unsupported_number", "provider_failure"])
def test_model_contract_and_private_failure_fallback(clients, measured, monkeypatch, mode):
    from types import SimpleNamespace

    a, _ = clients
    practice_id = submit(a).json()["id"]
    monkeypatch.setattr(speaking.settings, "pronunciation_api_key", "offline-fixture-token")
    seen = {}

    class ModelClient:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=self)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def create(self, **kwargs):
            seen.update(kwargs)
            if mode == "provider_failure":
                raise RuntimeError("offline-fixture-token")
            answer = json.dumps(
                {
                    "focus": "word_stress",
                    "summary": "Your pitch was 99999 Hz."
                    if mode == "unsupported_number"
                    else "Listen to the first syllable, then read the word again.",
                    "evidence_ids": ["finding:0"],
                    "steps": ["Listen to the reference.", "Repeat the current word."],
                }
            )
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=answer))]
            )

    monkeypatch.setattr(speaking, "AsyncOpenAI", ModelClient)
    a.put("/api/pronunciation/memory", json={"enabled": False})
    response = a.post(
        f"/api/pronunciation/practices/{practice_id}/coach", json={"model": "deepseek-v4-pro"}
    )
    assert response.status_code == 200
    assert response.json()["source"] == ("model" if mode == "success" else "local")
    assert "offline-fixture-token" not in response.text
    assert seen["model"] == "deepseek-v4-pro"
    assert json.loads(seen["messages"][1]["content"])["memory"]["facts"] == []
    assert (
        a.post(
            f"/api/pronunciation/practices/{practice_id}/coach", json={"model": "unknown"}
        ).status_code
        == 422
    )
