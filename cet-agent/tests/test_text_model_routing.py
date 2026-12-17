"""Exercise real SDK requests and public handlers against an offline transport."""
import importlib
import json
import sys
from types import SimpleNamespace

import httpx
import openai
import pytest
from fastapi import FastAPI
from openai import AsyncOpenAI as SDKClient, APIStatusError

from backend.config import settings


@pytest.fixture
def primary(monkeypatch):
    values = {
        "openai_api_key": "main-test-token", "openai_base_url": "https://api.deepseek.com/v1",
        "openai_model": "deepseek-flash", "llm_provider": "anthropic",
        "anthropic_api_key": "stale-anthropic-token",
        "writing_api_key": "stale-writing-token", "writing_base_url": "https://old-writing.invalid/v1",
        "writing_model": "old-writing-model", "judge_openai_api_key": "stale-judge-token",
        "judge_openai_base_url": "https://old-judge.invalid/v1", "judge_model": "old-judge-model",
        "speaking_api_key": "stale-speaking-token", "speaking_base_url": "https://old-speaking.invalid/v1",
        "speaking_model": "old-speaking-model", "pronunciation_api_key": "stale-pronunciation-token",
        "pronunciation_base_url": "https://old-pronunciation.invalid/v1", "embedding_api_key": "",
        "memory_api_key": "stale-memory-token", "memory_base_url": "https://old-memory.invalid/v1",
        "memory_model": "old-memory-model",
    }
    for name, value in values.items():
        monkeypatch.setattr(settings, name, value)


@pytest.fixture
async def upstream(primary, monkeypatch):
    state = SimpleNamespace(content="{}", reasoning="", status=200, requests=[], clients=[], tool_args=None)

    def respond(request):
        payload = json.loads(request.content)
        state.requests.append((request, payload))
        if state.status != 200:
            return httpx.Response(state.status, json={"error": {"message": "Insufficient Balance"}})
        if payload.get("stream"):
            delta = {"content": state.content, "reasoning_content": state.reasoning}
            chunk = {"id": "fixture", "object": "chat.completion.chunk", "created": 1,
                     "model": payload["model"], "choices": [{"index": 0, "delta": delta}]}
            return httpx.Response(200, text=f"data: {json.dumps(chunk)}\n\ndata: [DONE]\n\n",
                                  headers={"content-type": "text/event-stream"})
        message = {"role": "assistant", "content": state.content, "reasoning_content": state.reasoning}
        if state.tool_args is not None:
            tool = next(t["function"] for t in payload["tools"]
                        if t["function"]["name"] in ("ReadingMemory", "WritingMemory", "DiagnosisMemory"))
            message = {"role": "assistant", "content": None, "tool_calls": [{
                "id": "memory-fixture", "type": "function",
                "function": {"name": tool["name"], "arguments": json.dumps(state.tool_args)},
            }]}
        return httpx.Response(200, json={
            "id": "fixture", "object": "chat.completion", "created": 1, "model": payload["model"],
            "choices": [{"index": 0, "finish_reason": "tool_calls" if state.tool_args else "stop",
                         "message": message}],
        })

    state.respond = respond

    def client(**kwargs):
        if "http_client" not in kwargs:
            kwargs["http_client"] = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        value = SDKClient(**kwargs)
        state.clients.append(value)
        return value

    monkeypatch.setattr(openai, "AsyncOpenAI", client)
    for name, module in list(sys.modules.items()):
        if name.startswith("backend.") and hasattr(module, "AsyncOpenAI"):
            monkeypatch.setattr(module, "AsyncOpenAI", client)
    yield state
    for value in state.clients:
        await value.close()


def assert_primary(state, *, model="deepseek-flash", host="api.deepseek.com", structured=True):
    assert state.requests
    for request, body in state.requests:
        assert request.url.host == host
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer main-test-token"
        assert body["model"] == model
        if host == "api.deepseek.com":
            assert body["thinking"] == {"type": "disabled"}
        if structured:
            assert body["response_format"] == {"type": "json_object"}


def test_primary_overrides_all_old_routes_and_hides_key(primary):
    for task in ("chat", "writing", "pronunciation", "speaking", "judge", "memory"):
        route = settings.text_model(task)
        assert (route.api_key, route.base_url, route.model) == (
            "main-test-token", "https://api.deepseek.com/v1", "deepseek-flash")
        assert "main-test-token" not in repr(route)


def test_legacy_routes_are_atomic_and_model_selection_stays_on_provider(primary, monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "")
    route = settings.text_model("speaking")
    assert (route.api_key, route.base_url, route.model) == (
        "stale-speaking-token", "https://old-speaking.invalid/v1", "old-speaking-model")
    monkeypatch.setattr(settings, "speaking_base_url", "")
    assert settings.text_model("speaking").api_key == ""
    monkeypatch.setattr(settings, "openai_api_key", "main-test-token")
    monkeypatch.setattr(settings, "openai_base_url", "https://api.openai.com/v1")
    monkeypatch.setattr(settings, "openai_model", "gpt-5.6")
    assert settings.text_model("writing", "deepseek-v4-pro").model == "gpt-5.6"


def test_embedding_does_not_borrow_main_key(primary, monkeypatch):
    from backend.vocab import embedding
    def forbidden(**kwargs):
        pytest.fail("Missing embedding credentials must not construct a network client")
    monkeypatch.setattr(embedding, "AsyncOpenAI", forbidden)
    with pytest.raises(ValueError, match="EMBEDDING_API_KEY"):
        embedding._client()


def test_memory_legacy_route_requires_all_three_fields(primary, monkeypatch):
    from backend.learning_memory import memory_chat_model
    monkeypatch.setattr(settings, "openai_api_key", "")
    route = settings.text_model("memory")
    assert (route.api_key, route.base_url, route.model) == (
        "stale-memory-token", "https://old-memory.invalid/v1", "old-memory-model")
    for missing in ("memory_api_key", "memory_base_url", "memory_model"):
        with monkeypatch.context() as patch:
            patch.setattr(settings, missing, "")
            assert settings.text_model("memory").api_key == ""
            with pytest.raises(ValueError, match="OPENAI_API_KEY"):
                memory_chat_model()


@pytest.mark.asyncio
@pytest.mark.parametrize("module", ["backend.learning_memory", "backend.writing.memory", "backend.diagnosis.memory"])
@pytest.mark.parametrize("host,model", [("api.deepseek.com", "deepseek-flash"), ("api.openai.com", "gpt-5.6")])
async def test_langmem_extraction_uses_primary_and_keeps_tool_schema(upstream, monkeypatch, module, host, model):
    import langchain_openai
    original = langchain_openai.ChatOpenAI
    monkeypatch.setattr(settings, "openai_base_url", f"https://{host}/v1")
    monkeypatch.setattr(settings, "openai_model", model)
    upstream.tool_args = {
        "backend.learning_memory": {"source_attempt_id": "fixture", "cause": "evidence_helped", "focus": "information_location"},
        "backend.writing.memory": {"source_diagnosis_id": "fixture", "evidence_index": 0, "focus": "grammar"},
        "backend.diagnosis.memory": {"source_id": "fixture", "cause": "distractor_trap"},
    }[module]
    async with httpx.AsyncClient(transport=httpx.MockTransport(upstream.respond)) as client:
        monkeypatch.setattr(langchain_openai, "ChatOpenAI", lambda **kwargs: original(
            **kwargs, http_async_client=client))
        result = await importlib.import_module(module).extract_memories([upstream.tool_args])
    assert len(result) == 1 and result[0].model_dump() == upstream.tool_args
    assert_primary(upstream, host=host, model=model, structured=False)
    for _, body in upstream.requests:
        assert body["tools"] and "response_format" not in body
        if host == "api.openai.com":
            assert body["max_completion_tokens"] == 1200 and "temperature" not in body


@pytest.mark.asyncio
async def test_listening_generate_analysis_and_judge_use_primary(upstream):
    from backend.listening import generate, analyze, tag_pipeline
    from backend.api import vocab
    question = {"q_no": 1, "stem": "What?", "options": dict(zip("ABCD", ["one", "two", "three", "four"])), "answer": "A"}
    upstream.content = json.dumps({"section": "news", "transcript": "A complete sentence.", "questions": [question]})
    passage = await generate.generate_passage(level="cet4", section="news")
    assert passage["model_name"] == "deepseek-flash"
    upstream.content = json.dumps({"questions": [{"q_no": 1, "correct_reason": "原文明确说明。",
                                                 "evidence": "A complete sentence.", "distractors": {"B": "不符"}}]})
    assert len(await analyze.generate_analysis({**passage, "level": "cet4"})) == 1
    upstream.content = '{"tags":["科技"]}'
    route = settings.text_model("judge")
    client = tag_pipeline.AsyncOpenAI(api_key=route.api_key, base_url=route.base_url)
    assert await tag_pipeline._classify(client, route.model, route.base_url, "Science.") == ["科技"]
    upstream.content = '{"correct":true,"reason":"同义"}'
    assert json.loads(await vocab._complete("Judge JSON", "word"))["correct"]
    assert_primary(upstream)


@pytest.mark.asyncio
async def test_reading_generator_retains_validated_contract(upstream):
    from backend.reading.generator import generate_reading_exercise
    from test_reading import _banked_payload
    payload = _banked_payload(220)
    for question in payload["questions"]:
        question["evidence"] = "word word " + " ".join(f"[{n}]" for n in range(26, 36))
    upstream.content = json.dumps(payload)
    exercise, model = await generate_reading_exercise(level="cet4", exercise_type="banked_cloze")
    assert exercise.exercise_type == "banked_cloze" and len(exercise.questions) == 10
    assert model == "deepseek-flash"
    assert_primary(upstream)


@pytest.mark.asyncio
@pytest.mark.parametrize("module", ["generate", "analyze"])
async def test_billing_error_is_not_retried_or_rerouted(upstream, module):
    from backend.listening import generate, analyze
    upstream.status = 402
    with pytest.raises(APIStatusError) as caught:
        if module == "generate":
            await generate.generate_passage(level="cet4", section="news")
        else:
            await analyze.generate_analysis({"level": "cet4", "section": "news", "speakers": "single",
                "transcript": "Hi.", "questions": [
                {"q_no": 1, "stem": "What?", "options": dict.fromkeys("ABCD", "x"), "answer": "A"}]})
    assert caught.value.status_code == 402 and len(upstream.requests) == 1
    assert_primary(upstream)


@pytest.mark.asyncio
async def test_reasoning_content_is_never_used_as_final_answer(upstream):
    from backend.listening import generate, tag_pipeline
    from backend.reading import generator
    from backend.api import vocab
    from backend.agent.llm_client import get_llm_client
    upstream.content = ""
    upstream.reasoning = '{"correct":true,"tags":["科技"]}'
    route = settings.text_model()
    client = generate.AsyncOpenAI(api_key=route.api_key, base_url=route.base_url)
    assert await generate._call_llm(client, route.model, route.base_url, "JSON", "word") == ""
    assert await generator._call(client, route.model, "JSON", "word") == ""
    assert await vocab._complete("JSON", "word") == ""
    assert await tag_pipeline._classify(client, route.model, route.base_url, "word") == []
    assert [chunk async for chunk in get_llm_client().stream([], "JSON")] == []


@pytest.mark.asyncio
async def test_writing_http_accepts_old_client_and_reports_actual_model(upstream, monkeypatch):
    from backend.api import writing
    monkeypatch.setattr(settings, "openai_base_url", "https://api.openai.com/v1")
    monkeypatch.setattr(settings, "openai_model", "gpt-5.6")
    upstream.content = '{"topic":"Write an essay about learning English."}'
    app = FastAPI()
    app.include_router(writing.router, prefix="/api")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client:
        models = (await client.get("/api/writing/models")).json()
        assert models["default"] == "gpt-5.6" and models["models"][0]["id"] == "gpt-5.6"
        for selected in ("deepseek-flash", "deepseek-v4-pro", "gpt-5.6", None):
            payload = {"level": "CET-4"}
            if selected:
                payload["model"] = selected
            response = await client.post("/api/writing/generate-topic", json=payload)
            assert response.status_code == 200, response.text
            assert response.json()["model"] == "gpt-5.6"
    assert_primary(upstream, host="api.openai.com", model="gpt-5.6")
    for _, body in upstream.requests:
        assert body["max_completion_tokens"] == 4096
        assert "max_tokens" not in body and "thinking" not in body


@pytest.mark.asyncio
async def test_speaking_http_stream_uses_primary(upstream):
    from backend.api import speaking
    upstream.content = '{"emotion":"happy","gesture":"none"}\nHello there.'
    app = FastAPI()
    app.include_router(speaking.router, prefix="/api")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client:
        response = await client.post("/api/speaking/free", json={"transcript": "Hello", "history": []})
        assert response.status_code == 200 and "Hello there" in response.text
    assert_primary(upstream, structured=False)


@pytest.mark.asyncio
async def test_subtitles_memory_and_diagnosis_use_shared_stream(upstream):
    from backend.listening import subtitles
    from backend.vocab import memory_agent
    from backend.diagnosis import agents
    from backend.diagnosis.schemas import WrongAnswerContext
    subtitles._cache.clear()
    upstream.content = '{"translations":[{"id":1,"zh":"你好。"}]}'
    assert (await subtitles.translated_subtitles("Hello."))["sentences"][0]["zh"] == "你好。"
    upstream.content = json.dumps({"strategy": "context", "strategy_label": "语境联结",
        "memory_hook_zh": "把 access 放进访问资源的动作里记忆。", "context_en": "We access the library.",
        "context_zh": "我们访问图书馆。", "cloze_en": "We _____ the library.", "recall_prompt_zh": "填入表示访问的单词。"})
    card = await memory_agent.generate_memory_card(memory_agent.MemoryAgentInput(level="cet4", word="access", meaning="访问"))
    assert card.source == "ai"
    upstream.content = json.dumps({"agent": "evidence", "title": "证据分析", "finding_zh": "结合原文核对选项。", "confidence": 0.5})
    context = WrongAnswerContext(module="reading", attempt_id="fixture", q_no=1, level="cet4",
        exercise_type="careful_reading", question="Why?", user_answer="A", correct_answer="B", source_text="Source.")
    assert (await agents._ask_agent("evidence", context)).used_model
    assert_primary(upstream, structured=False)


@pytest.mark.asyncio
async def test_pronunciation_and_word_coaching_use_primary_without_changing_scores(upstream, monkeypatch, tmp_path):
    from backend.api import pronunciation, word_pronunciation
    from backend.word_pronunciation_harness import fallback_advice
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    pronunciation.initialize()
    word_pronunciation.initialize()
    upstream.content = json.dumps({"focus": "general", "summary": "Listen to the current target.",
        "evidence_ids": [], "steps": ["Use the reference as a model.", "Record one complete attempt."]})
    app = FastAPI()
    app.include_router(pronunciation.router, prefix="/api")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client:
        response = await client.post("/api/pronunciation/coach-stream", json={"question": "How to practice?"})
        assert response.status_code == 200 and '"source": "model"' in response.text
        assert '"model": "deepseek-flash"' in response.text
    result = {"word": {"en": "challenge"}, "score": {"status": "unavailable", "total": None}, "findings": []}
    upstream.content = fallback_advice(result).model_dump_json()
    advice, trace = await word_pronunciation.coaching(result, "fixture-owner", "How to practice?")
    assert advice["source"] == "model" and trace[-1]["status"] == "completed"
    assert result["score"] == {"status": "unavailable", "total": None}
    assert_primary(upstream)
