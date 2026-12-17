"""No real settings files, study records or third-party requests."""

import json
import os
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI

from backend.agent import llm_client
from backend.api import model_settings as api
from backend.config import Settings
from backend.model_store import ModelStore

pytestmark = pytest.mark.asyncio
base = "/api/settings/models"
token = "fake-setting-credential-example"
endpoint = "https://text.invalid/v1"


@pytest.fixture
async def ui(tmp_path, monkeypatch):
    config = Settings(
        _env_file=None,
        data_dir=tmp_path,
        openai_api_key="",
        anthropic_api_key="",
        embedding_api_key="",
        asr_api_key="",
        tts_api_key="",
    )
    config._model_routes = {}
    store = ModelStore(config)
    store.load()
    monkeypatch.setattr(api, "store", store)
    monkeypatch.setattr(llm_client, "settings", config)
    app = FastAPI()
    app.include_router(api.router, prefix="/api")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 3123)),
        base_url="http://127.0.0.1:8000",
        headers={"X-CET-Settings": "1", "Origin": "http://127.0.0.1:8000"},
    ) as client:
        yield SimpleNamespace(c=client, config=config, store=store)


def row(response, name="main"):
    assert response.status_code == 200, response.text
    assert token not in response.text
    return next(item for item in response.json()["channels"] if item["id"] == name)


async def body(ui, **kw):
    data = (await ui.c.get(base)).json()
    return dict(
        {
            "revision": data["revision"],
            "model": "local-model",
            "protocol": "openai",
            "base_url": endpoint,
            "api_key": token,
        },
        **kw,
    )


async def save(ui, name="main", **kw):
    return await ui.c.put(base + "/" + name, json=await body(ui, **kw))


async def test_routes_retention_reloading_and_restore(ui):
    ui.config.openai_api_key = "existing-env-token"
    initial = await ui.c.get(base)
    assert "existing-env-token" not in initial.text and row(initial)["source"] == "environment"
    response = await save(ui)
    assert row(response)["source"] == "custom" and row(response)["has_key"]
    assert row(response, "chat")["source"] == "inherited"
    assert ui.config.text_model("writing").api_key == token
    if os.name == "nt":
        assert token.encode() not in ui.store.path.read_bytes()
    else:
        assert ui.store.path.stat().st_mode & 0o077 == 0
    assert (
        await ui.c.delete(base + "/main", params={"revision": initial.json()["revision"]})
    ).status_code == 409
    updated = await save(ui, api_key="", model="updated")
    assert row(updated)["model"] == "updated"
    assert ui.config.text_model("memory").api_key == token
    # Only the persisted snapshot should matter after restarting.
    other = Settings(_env_file=None, data_dir=ui.config.data_dir)
    ModelStore(other).load()
    assert other.text_model().api_key == token and other.text_model().model == "updated"
    result = await ui.c.delete(base + "/main", params={"revision": updated.json()["revision"]})
    assert (
        row(result)["source"] == "environment"
        and ui.config.text_model().api_key == "existing-env-token"
    )
    assert not (ui.store.path.parent / ".env").exists()


async def test_chat_override_separate_from_generation_and_credentials(ui, monkeypatch):
    await save(ui)
    assert (await save(ui, "chat", base_url="https://other.invalid", api_key="")).status_code == 422
    assert (await save(ui, "chat", protocol="anthropic", api_key="")).status_code == 422
    updated = await save(
        ui,
        "chat",
        protocol="anthropic",
        base_url="https://chat.invalid/v1/messages",
        model="claude-test",
        api_key="other-fake-key",
    )
    assert (
        row(updated, "chat")["base_url"] == "https://chat.invalid"
        and "other-fake-key" not in updated.text
    )
    monkeypatch.setattr(llm_client, "AsyncAnthropic", lambda **kwargs: kwargs)
    monkeypatch.setattr(llm_client, "AsyncOpenAI", lambda **kwargs: kwargs)
    assert llm_client.get_home_llm_client()._client["api_key"] == "other-fake-key"
    assert llm_client.get_llm_client()._client["api_key"] == token
    assert ui.config.text_model().base_url == endpoint
    assert ui.config.text_model("writing").model == "local-model"


async def test_specialized_model_overrides(ui):
    await save(ui)
    for channel in ["writing", "speaking", "memory", "judge", "pronunciation"]:
        assert (
            row(await save(ui, channel, model=channel + "-test", api_key=""), channel)["source"]
            == "custom"
        )
    await save(ui, model="main-2", base_url="https://changed.invalid/v1", api_key="replacement-key")
    assert ui.config.text_model("writing").api_key == token
    assert ui.config.text_model("writing").model == "writing-test"
    assert ui.config.text_model("chat").model == "main-2"
    assert (await save(ui, "writing", protocol="embeddings")).status_code == 422


async def test_independent_media_and_local_channels(ui):
    assert row(
        await save(
            ui, "tts", protocol="edge", voice="en-US-JennyNeural", male_voice="en-US-GuyNeural"
        ),
        "tts",
    )["configured"]
    assert not ui.config.service_model("tts").api_key
    assert (
        row(await save(ui, "tts", protocol="minimax", voice="sample"), "tts")["voice"] == "sample"
    )
    await save(ui, "embedding", protocol="embeddings")
    assert not ui.config.effective_asr_api_key
    assert row(await save(ui, "asr", protocol="dashscope"), "asr")["has_key"]
    local = await save(ui, base_url="http://localhost:1234/v1/chat/completions", api_key="")
    assert row(local)["configured"] and not row(local)["has_key"]
    assert ui.config.text_model().base_url == "http://localhost:1234/v1"
    assert (await save(ui, base_url="https://other.invalid/v1", api_key="")).status_code == 422


@pytest.mark.parametrize("protocol", ["edge", "minimax"])
async def test_speech_roles_preview_and_reload(ui, monkeypatch, protocol):
    from unittest.mock import AsyncMock

    from backend.api import speech
    from backend.listening import tts

    options = dict(
        listening_female="en-GB-SoniaNeural", listening_male="en-GB-RyanNeural",
        narrator="en-US-JennyNeural", speaking_speed=0.8, cet4_speed=1.05,
        cet6_speed=1.15, narrator_speed=0.9,
    )
    voice = "en-US-AriaNeural"
    data = dict(protocol=protocol, voice=voice, speech=options)
    synth = AsyncMock(return_value=b"sample")
    monkeypatch.setattr(api, "synthesize_speech", synth)
    res = await ui.c.post(base + "/tts/preview/cet6_male", json=await body(ui, **data))
    assert res.status_code == 200 and res.content == b"sample"
    assert not ui.store.path.exists()
    assert synth.await_args.kwargs["voice"] == options["listening_male"]
    assert synth.await_args.kwargs["speed"] == 1.15
    for bad in ({"cet4_speed": 0.49}, {"narrator_speed": 2.1}, {"listening_male": " "}):
        invalid = await save(ui, "tts", **{**data, "speech": {**options, **bad}})
        assert invalid.status_code == 422 and token not in invalid.text
    res = await save(ui, "tts", **data)
    assert row(res, "tts")["speech"]["speaking_speed"] == 0.8
    ui.store.load()
    route = ui.config.service_model("tts")
    assert route.voice == voice and not ui.store.unreadable
    monkeypatch.setattr(speech, "settings", ui.config)
    monkeypatch.setattr(speech, "synthesize_speech", synth)
    res = await speech.tts(speech.TTSRequest(text="Hello"))
    assert res.headers["X-TTS-Voice"] == voice
    assert synth.await_args.kwargs["speed"] == 0.8
    for level, speed in [("cet4", 1.05), ("cet6", 1.15)]:
        segments = tts.plan_segments(
            dict(id=3, speakers="dual", level=level, transcript="M: Hello.\nW: Hi."),
            route.speech_options(),
        )
        assert [(s.voice, s.speed) for s in segments] == [
            (options["listening_male"], speed), (options["listening_female"], speed),
            (options["narrator"], 0.9),
        ]


async def test_legacy_speech_settings_keep_their_defaults(ui):
    await save(ui, "tts", protocol="edge", voice="en-US-JennyNeural", male_voice="en-US-GuyNeural")
    ui.store.load()
    options = row(await ui.c.get(base), "tts")["speech"]
    assert options["narrator"] == options["listening_female"] == "en-US-JennyNeural"
    assert options["listening_male"] == "en-US-GuyNeural"
    assert options["speaking_speed"] == options["cet4_speed"] == options["narrator_speed"] == 1
    assert options["cet6_speed"] == 1.25
    await save(ui, "tts", protocol="minimax", voice="speaker")
    ui.store.load()
    assert ui.config.service_model("tts").speech_options().cet6_alt_male == "Indonesian_casual_reporter_vv2"


async def test_request_scope_and_redaction(ui):
    ui.config.openai_api_key = token
    ui.config.openai_base_url = endpoint + "/" + token
    ui.config.openai_model = token
    view = await ui.c.get(base)
    assert token not in view.text and row(view)["base_url"] == "" and row(view)["model"] == ""
    for headers in (
        {"Origin": "https://example.invalid"},
        {"X-CET-Settings": ""},
        {"Host": "foo.invalid"},
        {"Sec-Fetch-Site": "cross-site"},
    ):
        assert (await ui.c.get(base, headers=headers)).status_code == 403
    data = await body(ui)
    invalid = await ui.c.put(base + "/main", json={**data, "bogus": token})
    assert invalid.status_code == 422 and token not in invalid.text
    invalid = await ui.c.put(
        base + "/main", headers={"content-type": "application/json"}, content=token
    )
    assert invalid.status_code == 422 and token not in invalid.text
    for url in [
        "http://example.invalid",
        "file:///path",
        "https://u:p@x.invalid",
        "https://example.invalid/v1?key=" + token,
        "https://example.invalid/path#fragment",
        "https://example.invalid:abc",
        "http://127.0.0.1@other.invalid",
    ]:
        r = await save(ui, base_url=url)
        assert r.status_code == 422 and token not in r.text
    assert not ui.store.path.exists()


async def test_write_failure_keeps_active_model(ui, monkeypatch):
    await save(ui)
    old = ui.store.path.read_bytes()

    def fail(*args):
        raise OSError(token)

    monkeypatch.setattr(os, "replace", fail)
    result = await save(ui, model="bad")
    assert result.status_code == 503 and token not in result.text
    assert ui.store.path.read_bytes() == old and ui.config.text_model().model == "local-model"
    ui.store.path.write_bytes(b"broken")
    ui.store.load()
    assert (await ui.c.get(base)).status_code == 503
    assert ui.store.path.read_bytes() == b"broken"


async def test_probe_is_non_persistent_and_has_no_raw_provider_errors(ui, monkeypatch):
    requests = []
    provider = SimpleNamespace(status=200, data={"choices": [{"message": {"content": "OK"}}]})

    def dispatch(request):
        requests.append(request)
        return httpx.Response(provider.status, json=provider.data)

    original = httpx.AsyncClient
    monkeypatch.setattr(
        api.httpx,
        "AsyncClient",
        lambda **kw: original(transport=httpx.MockTransport(dispatch), **kw),
    )
    response = await ui.c.post(base + "/main/test", json=await body(ui))
    assert response.status_code == 200
    assert requests[0].headers["authorization"] == "Bearer " + token
    assert requests[0].url.path == "/v1/chat/completions"
    assert json.loads(requests[0].content)["messages"] == [
        {"role": "user", "content": "Reply with OK."}
    ]
    provider.data = {"content": [{"type": "text", "text": "OK"}]}
    assert (
        await ui.c.post(base + "/chat/test", json=await body(ui, protocol="anthropic"))
    ).status_code == 200
    assert requests[-1].headers["x-api-key"] == token and requests[-1].url.path == "/v1/messages"
    provider.data = {"data": [{"embedding": [1]}]}
    assert (
        await ui.c.post(base + "/embedding/test", json=await body(ui, protocol="embeddings"))
    ).status_code == 422
    provider.status = 401
    provider.data = {"error": {"message": token}}
    failed = await ui.c.post(base + "/main/test", json=await body(ui))
    assert failed.status_code == 502 and token not in failed.text
    assert not ui.store.path.exists()


async def test_model_list_protocol_paging_saved_key_and_redaction(ui, monkeypatch):
    requests = []

    def dispatch(request):
        requests.append(request)
        assert request.method == "GET" and request.url.path == "/v1/models"
        if request.headers.get("x-api-key"):
            assert "authorization" not in request.headers
            assert request.headers["x-api-key"] == token
            if "after_id" not in request.url.params:
                return httpx.Response(
                    200, json={"data": [{"id": "model-z"}], "has_more": True, "last_id": "model-z"}
                )
            assert request.url.params["after_id"] == "model-z"
        else:
            assert request.headers["authorization"] == "Bearer " + token
        return httpx.Response(
            200,
            json={
                "data": [{"id": "model-x"}, {"id": "model-x"}, {"id": "  "}, {"id": token}, None]
            },
        )

    original = httpx.AsyncClient
    monkeypatch.setattr(
        api.httpx,
        "AsyncClient",
        lambda **kw: original(transport=httpx.MockTransport(dispatch), **kw),
    )
    path = base + "/main/list"
    res = await ui.c.post(path, json=await body(ui, model=""))
    assert res.json() == {"models": ["model-x"]} and not ui.store.path.exists()
    initial = await save(ui, protocol="anthropic", model="model-z")
    assert row(initial)["protocols"] == ["openai", "anthropic"]
    assert row(initial, "writing")["protocol"] == "anthropic"
    before = ui.store.path.read_bytes()
    payload = await body(ui, model="", api_key="", protocol="anthropic")
    res = await ui.c.post(path, json=payload)
    assert res.json() == {"models": ["model-x", "model-z"]}
    assert ui.store.path.read_bytes() == before and token not in res.text
    for changes in ({"base_url": "https://different.invalid"}, {"protocol": "openai"}):
        res = await ui.c.post(path, json={**payload, **changes})
        assert res.status_code == 422
    assert len(requests) == 3
    ui.store.load()
    assert not ui.store.unreadable and ui.config.text_model("speaking").protocol == "anthropic"


@pytest.mark.parametrize("status", [200, 302, 401, 403, 404, 429])
async def test_model_list_no_redirects_no_error_body_leaks(ui, monkeypatch, status):
    requests = []

    def dispatch(request):
        requests.append(request)
        return httpx.Response(
            status, headers={"location": "https://other.invalid"}, json={"error": token, "data": []}
        )

    original = httpx.AsyncClient
    monkeypatch.setattr(
        api.httpx,
        "AsyncClient",
        lambda **kw: original(transport=httpx.MockTransport(dispatch), **kw),
    )
    res = await ui.c.post(base + "/main/list", json=await body(ui, model=""))
    assert res.status_code == 502 and token not in res.text and len(requests) == 1
    assert not ui.store.path.exists()


async def test_anthropic_main_exercises_and_memory(ui, monkeypatch):
    import httpx2
    from anthropic import AsyncAnthropic

    from backend import learning_memory
    from backend.agent import text_client
    from backend.reading import generator
    from backend.writing import llm

    def dispatch(request):
        assert request.url.path == "/v1/messages" and request.headers["x-api-key"] == token
        payload = json.loads(request.content)
        assert payload["model"] == "test-text"
        assert payload["messages"] == [{"role": "user", "content": "question"}]
        assert "JSON" in payload["system"] and "response_format" not in payload
        return httpx2.Response(
            200,
            json={
                "id": "sample",
                "type": "message",
                "role": "assistant",
                "model": "test-text",
                "content": [{"type": "text", "text": "{}"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    monkeypatch.setattr(
        text_client,
        "AsyncAnthropic",
        lambda **kwargs: AsyncAnthropic(
            **kwargs, http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(dispatch))
        ),
    )
    monkeypatch.setattr(learning_memory, "settings", ui.config)
    monkeypatch.setattr(llm, "settings", ui.config)
    await save(ui, protocol="anthropic", model="test-text")
    assert isinstance(llm_client.get_llm_client(), llm_client.AnthropicClient)
    assert isinstance(llm_client.get_home_llm_client(), llm_client.AnthropicClient)
    memory = learning_memory.memory_chat_model()
    assert memory.anthropic_api_url == "https://text.invalid"
    async with llm.DeepSeekWritingRunner().client as client:
        assert await generator._call(client, "test-text", "system", "question") == "{}"
