"""An unreadable local model file must never reactivate external defaults."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from backend import generation_guard, speech_synthesis
from backend.agent import llm_client
from backend.api import model_settings, speech, vocab
from backend.config import Settings, TextModel
from backend.listening import analyze, generate, tag_pipeline
from backend.model_store import _PROTOCOLS, ModelStore, _encode
from backend.vocab import embedding


def test_saved_routes_match_supported_protocols():
    assert _PROTOCOLS == {
        name: set(protocols) for name, (_, _, protocols) in model_settings.CHANNELS.items()
    }


@pytest.mark.parametrize("channel", ["main", "unknown"])
def test_malformed_but_decodable_configuration_disables_external_requests(tmp_path, channel):
    config = Settings(_env_file=None, data_dir=tmp_path, anthropic_api_key="fallback")
    store = ModelStore(config)
    payload = _encode({channel: TextModel("", "https://test.invalid", "sample")})
    store.path.write_bytes(payload)
    store.load()
    assert store.unreadable and config.model_requests_blocked
    assert not config.text_model("chat").api_key
    assert store.path.read_bytes() == payload


@pytest.mark.parametrize("tts_provider", ["edge", "minimax"])
async def test_unreadable_on_first_start_keeps_local_exercises_only(tmp_path, monkeypatch, tts_provider):
    config = Settings(
        _env_file=None, data_dir=tmp_path, openai_api_key="legacy",
        llm_provider="anthropic", anthropic_api_key="fallback", judge_provider="anthropic",
        asr_api_key="legacy", embedding_api_key="legacy", tts_provider=tts_provider,
        tts_api_key="legacy", speaking_api_key="legacy", writing_api_key="legacy",
    )
    store = ModelStore(config)
    store.path.write_bytes(b"broken")
    store.load()
    assert store.unreadable and config.model_requests_blocked
    monkeypatch.setattr(model_settings, "store", store)
    with pytest.raises(HTTPException) as error:
        model_settings.overview()
    assert error.value.status_code == 503 and "暂停模型请求" in error.value.detail

    def forbidden(*args, **kwargs):
        pytest.fail("No external services should be called without a trusted snapshot")

    for module in (generation_guard, llm_client, vocab, speech, speech_synthesis, embedding,
                   analyze, generate, tag_pipeline):
        monkeypatch.setattr(module, "settings", config)
        for client in ("AsyncOpenAI", "AsyncAnthropic"):
            if hasattr(module, client):
                monkeypatch.setattr(module, client, forbidden)
    monkeypatch.setattr("edge_tts.Communicate", forbidden)
    monkeypatch.setattr(generate, "build_system_prompt", lambda **kwargs: "")
    assert not generation_guard.generation_enabled()
    assert not speech_synthesis.tts_available()
    assert not config.effective_asr_api_key
    assert not config.effective_writing_api_key
    for task in ("main", "chat", "speaking", "pronunciation", "judge", "memory", "writing"):
        assert not config.text_model(task).api_key
    for factory in (llm_client.get_llm_client, llm_client.get_home_llm_client, embedding._client):
        with pytest.raises(ValueError):
            factory()
    with pytest.raises(RuntimeError):
        await speech_synthesis.synthesize_speech("test")
    audio = SimpleNamespace(read=AsyncMock())
    with pytest.raises(HTTPException) as error:
        await speech.asr(audio)
    assert error.value.status_code == 503
    audio.read.assert_not_awaited()
    with pytest.raises(ValueError):
        await generate.generate_passage(level="cet4", section="news")
    with pytest.raises(ValueError):
        await analyze.generate_analysis({"questions": [{"q_no": 1}], "transcript": "hello"})
    with pytest.raises(ValueError):
        await tag_pipeline.tag_passages()
    with pytest.raises(ValueError):
        await vocab._complete("test", "test")
    local = await vocab.judge(vocab.JudgeRequest(
        direction="en_to_zh", reference_en="book", reference_zh="书", answer="书",
    ))
    assert local.correct
    with pytest.raises(OSError):
        store.commit("main", None)
    assert store.path.read_bytes() == b"broken"


def test_hot_load_keeps_trusted_routes_and_restored_file_unblocks_cold_start(tmp_path):
    config = Settings(_env_file=None, data_dir=tmp_path, openai_api_key="legacy")
    hot = ModelStore(config)
    hot.load()
    assert config.text_model().api_key == "legacy"
    route = TextModel("saved", "https://provider.invalid/v1", "saved-model")
    hot.commit("main", route)
    original = hot.path.read_bytes()
    hot.path.write_bytes(b"broken")
    hot.load()
    assert hot.unreadable and not config.model_requests_blocked
    assert config.text_model() == route
    hot.path.unlink()
    hot.load()
    assert hot.unreadable and config.text_model() == route
    hot.path.write_bytes(b"broken")
    cold = ModelStore(Settings(_env_file=None, data_dir=tmp_path, openai_api_key="legacy"))
    cold.load()
    assert cold.config.model_requests_blocked and not cold.config.text_model().api_key
    cold.path.write_bytes(original)
    cold.load()
    assert not cold.unreadable and not cold.config.model_requests_blocked
    assert cold.config.text_model() == route
