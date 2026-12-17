"""Runtime service routes exercised with offline transports and an in-memory vector index."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from fastapi import HTTPException
from openai import AsyncOpenAI
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from backend import speech_synthesis
from backend.api import speech
from backend.config import Settings, TextModel
from backend.db.models import Base
from backend.db.session import _load_sqlite_vec
from backend.model_store import ModelStore
from backend.vocab import embedding, similarity


def offline(monkeypatch, handler):
    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(handler), **kw))


def test_backfill_loads_saved_route_and_stops_on_unreadable_settings(monkeypatch, tmp_path):
    config = Settings(_env_file=None, data_dir=tmp_path)
    route = TextModel("test-key", "https://embedding.invalid/v1", "example", protocol="embeddings")
    store = ModelStore(config)
    store.commit("embedding", route)
    config._model_routes = {}
    monkeypatch.setattr(embedding, "settings", config)
    embedding.load_cli_model_settings()
    assert config.service_model("embedding") == route
    store.path.write_bytes(b"malformed")
    with pytest.raises(SystemExit):
        embedding.load_cli_model_settings()


async def test_asr_snapshots_endpoint_key_and_model_before_reading_audio(monkeypatch):
    route = TextModel("asr-test", "https://asr.invalid", "test-asr")
    resolver = Mock(return_value=route)
    monkeypatch.setattr(speech, "settings", SimpleNamespace(service_model=resolver, asr_language_hints=[]))

    async def read():
        resolver.return_value = TextModel("new", "https://changed.invalid", "new-model")
        return b"voice"

    def respond(request):
        assert request.url.host == "asr.invalid"
        assert request.headers["authorization"] == "Bearer asr-test"
        assert json.loads(request.content)["model"] == "test-asr"
        return httpx.Response(200, json={"output": {"text": "hello"}})

    offline(monkeypatch, respond)
    result = await speech.asr(SimpleNamespace(read=read, content_type="audio/wav"))
    assert result["transcript"] == "hello"
    resolver.assert_called_once_with("asr")


@pytest.mark.parametrize("status", [200, 401, 500])
async def test_asr_errors_exclude_upstream_body(monkeypatch, caplog, status):
    route = TextModel("asr-test", "https://asr.invalid", "test-asr")
    monkeypatch.setattr(speech, "settings", SimpleNamespace(service_model=lambda _: route, asr_language_hints=[]))
    offline(monkeypatch, lambda _: httpx.Response(status, text="private-upstream-error"))
    with pytest.raises(HTTPException) as error:
        await speech.asr(SimpleNamespace(read=AsyncMock(return_value=b"voice"), content_type="audio/wav"))
    assert error.value.status_code == 502
    assert "private-upstream-error" not in error.value.detail + caplog.text


async def test_tts_response_describes_the_route_used_for_synthesis(monkeypatch):
    route = TextModel("voice-test", "https://voice.invalid/v1", "speech-test",
                      protocol="minimax", voice="demo")
    resolver = Mock(return_value=route)
    config = SimpleNamespace(service_model=resolver)
    monkeypatch.setattr(speech, "settings", config)
    monkeypatch.setattr(speech_synthesis, "settings", config)

    def respond(request):
        assert request.url.host == "voice.invalid"
        assert request.headers["authorization"] == "Bearer voice-test"
        assert json.loads(request.content)["voice_setting"]["voice_id"] == "demo"
        resolver.return_value = TextModel("", "", "", protocol="edge", voice="en-US-JennyNeural")
        return httpx.Response(200, json={"base_resp": {"status_code": 0}, "data": {"audio": "4142"}})

    offline(monkeypatch, respond)
    response = await speech.tts(speech.TTSRequest(text="Hello"))
    assert response.body == b"AB"
    assert response.headers["X-TTS-Provider"] == "minimax"
    assert response.headers["X-TTS-Voice"] == "demo"
    resolver.assert_called_once_with("tts")


async def test_embedding_model_switch_filters_cached_vectors_without_deleting_them(monkeypatch):
    first = TextModel("test-key", "https://embedding.invalid/v1", "first")
    second = TextModel("other-key", "https://other.invalid/v1", "second")
    resolver = Mock(return_value=first)
    config = SimpleNamespace(service_model=resolver, embedding_dim=2)
    monkeypatch.setattr(embedding, "settings", config)
    monkeypatch.setattr(similarity, "settings", config)

    def respond(request):
        assert request.url.host == "embedding.invalid"
        assert request.headers["authorization"] == "Bearer test-key"
        assert json.loads(request.content)["model"] == "first"
        resolver.return_value = second
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [1.0, 0.0]}]})

    def client(**kwargs):
        return AsyncOpenAI(**kwargs, http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)))

    monkeypatch.setattr(embedding, "AsyncOpenAI", client)
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    event.listen(engine.sync_engine, "connect", _load_sqlite_vec)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.execute(text(
                "CREATE VIRTUAL TABLE vec_embedding_items USING vec0(id INTEGER PRIMARY KEY, embedding FLOAT[2])"
            ))
        async with AsyncSession(engine) as session:
            saved = await embedding.upsert_embedding(session, entity_type="word", entity_ref="1",
                                                      text_content="book", book_code="cet4")
            assert saved.model == "first"
            resolver.assert_called_once_with("embedding")
            assert not await embedding.search_similar(session, query_vector=[1, 0])
            assert not await similarity._fetch_vectors_by_word_ids(session, [1], "second")
            resolver.return_value = first
            hits = await embedding.search_similar(session, query_vector=[1, 0])
            assert [hit["entity_ref"] for hit in hits] == ["1"]
            config.embedding_dim = 3
            with pytest.raises(ValueError, match="维度"):
                await embedding.upsert_embedding(session, entity_type="word", entity_ref="1",
                                                 text_content="replacement")
            assert await embedding.fetch_vector(session, saved.id, 2) == [1.0, 0.0]
    finally:
        await engine.dispose()
