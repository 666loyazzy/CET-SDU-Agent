"""Offline checks for per-request character selection in the speaking API."""

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import speech_synthesis
from backend.api import speaking
from backend.speaking.topics import LEVEL_HINTS, TOPICS, get_topic


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(speaking.router, prefix="/api")
    with TestClient(app) as http:
        yield http


@pytest.mark.parametrize("mode", ["free", "practice"])
@pytest.mark.parametrize("level", ["cet4", "cet6"])
def test_character_per_turn_and_original_default(client, monkeypatch, mode, level):
    prompts = []

    async def capture(system, messages, character):
        prompts.append((system, messages, character))
        yield {"type": "meta", "emotion": "happy", "gesture": None}
        yield {"type": "text", "delta": "Hi!"}
        yield {"type": "done"}

    monkeypatch.setattr(speaking, "_stream_llm", capture)
    for chosen in ("taffy", "nailong", None, "local", "luna", "taffy"):
        expected = chosen or "luna"
        history = [{"role": "assistant", "content": "Welcome!"}]
        payload = {"level": level, "transcript": "Hi", "history": history}
        if chosen:
            payload["character"] = chosen
        if chosen == "local":
            payload["filename"] = "private-avatar.model3.json"
        if mode == "practice":
            payload["topic_id"] = "restaurant"
        r = client.post(f"/api/speaking/{mode}", json=payload)
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        assert "event: meta" in r.text and "Hi!" in r.text and "event: done" in r.text
        system, messages, character = prompts[-1]
        assert character == expected
        assert ("Luna" in system) == (expected == "luna")
        assert ("Taffy" in system) == (expected == "taffy")
        assert ("Nailong" in system) == (expected == "nailong")
        if expected == "taffy":
            assert "fictional campus radio host with pink hair and headphones" in system
            assert "Never claim to be a real streamer" in system
            assert "Do not imitate a real person's voice" in system
        assert "private-avatar" not in system
        assert LEVEL_HINTS[level] in system and speaking.STREAM_FORMAT_HINT in system
        assert (get_topic("restaurant").role_prompt in system) == (mode == "practice")
        assert messages == [*history, {"role": "user", "content": "Hi"}]


@pytest.mark.parametrize("level", ["cet4", "cet6"])
def test_static_openings_are_scoped_to_character_and_level(client, level):
    for topic in TOPICS:
        body = {"topic_id": topic.id, "level": level}
        uri = "/api/speaking/opening"
        assert client.post(uri, json=body).json() == {"reply": topic.opening_line(level)}
        for character in ("taffy", "nailong", "local"):
            reply = client.post(uri, json={**body, "character": character}).json()["reply"]
            assert reply and "Luna" not in reply and "Alex" not in reply
            for name in ("Taffy", "Nailong"):
                if name.lower() != character:
                    assert name not in reply
                elif topic.id in {"chitchat", "interview"}:
                    assert name in reply


@pytest.mark.parametrize("mode", ["free", "practice", "opening"])
def test_unknown_character_is_rejected(client, mode):
    payload = {"topic_id": "restaurant", "character": "unknown", "transcript": "Hi"}
    r = client.post(f"/api/speaking/{mode}", json=payload)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "character"]


@pytest.mark.parametrize("mode", ["practice", "opening"])
def test_unknown_topic_is_still_rejected(client, mode):
    payload = {"topic_id": "missing", "character": "taffy", "transcript": "Hi"}
    assert client.post(f"/api/speaking/{mode}", json=payload).status_code == 404


async def test_meta_only_fallback_matches_character(monkeypatch):
    async def meta_only():
        delta = SimpleNamespace(content='{"emotion":"warm","gesture":null}')
        yield SimpleNamespace(choices=[SimpleNamespace(delta=delta)])

    async def create(**_):
        return meta_only()

    chat = SimpleNamespace(completions=SimpleNamespace(create=create))
    monkeypatch.setattr(speaking.settings, "openai_api_key", "offline-test-key")
    monkeypatch.setattr(speaking, "AsyncOpenAI", lambda **_: SimpleNamespace(chat=chat))
    for character in ("taffy", "nailong", "luna", "local"):
        events = [e async for e in speaking._stream_llm("prompt", [], character)]
        assert [e["type"] for e in events] == ["meta", "text", "done"]
        assert bool(events[1]["delta"])
        assert ("Yawns" in events[1]["delta"]) == (character == "luna")


@pytest.mark.parametrize(
    ("provider", "key", "expected"),
    [
        ("edge", "ignored", "en-US-AriaNeural"),
        ("minimax", "offline-key", "English_UpbeatWoman"),
        ("auto", "", "en-US-AriaNeural"),
        ("auto", "offline-key", "English_UpbeatWoman"),
    ],
)
def test_taffy_voice_follows_tts_provider(monkeypatch, provider, key, expected):
    monkeypatch.setattr(speech_synthesis.settings, "tts_provider", provider)
    monkeypatch.setattr(speech_synthesis.settings, "tts_api_key", key)
    monkeypatch.setattr(speech_synthesis.settings, "tts_voice", "English_CalmWoman")
    monkeypatch.setattr(speech_synthesis.settings, "tts_edge_voice", "en-US-JennyNeural")
    assert speech_synthesis.effective_voice("cet-taffy") == expected
    default = "en-US-JennyNeural" if expected == "en-US-AriaNeural" else "English_CalmWoman"
    assert speech_synthesis.effective_voice() == default
