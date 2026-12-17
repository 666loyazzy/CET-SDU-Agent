import json

import httpx
import pytest
from fastapi import FastAPI

import backend.api.word_memory_agent as api_module
from backend.api.word_memory_agent import router
from backend.vocab import memory_agent
from backend.vocab.memory_agent import (
    MemoryAgentInput,
    build_quick_memory_card,
    generate_memory_card,
)


def test_quick_card_uses_the_learners_example_for_active_recall():
    card = build_quick_memory_card(
        MemoryAgentInput(
            level="cet4",
            word="access",
            meaning="访问；获取",
            example="Students can access the library online.",
            example_translation="学生可以在线访问图书馆。",
            trigger="forgotten",
        )
    )

    assert card.strategy == "retrieval"
    assert card.cloze_en == "Students can _____ the library online."
    assert card.context_zh == "学生可以在线访问图书馆。"
    assert card.source == "quick_fallback"


@pytest.mark.parametrize("trigger", ["manual", "marked", "forgotten", "repeat_view"])
@pytest.mark.parametrize("example", ["a", "access access", "access _____", "access " + "x" * 3993])
def test_fallback_is_valid_for_long_input_and_does_not_reveal_cloze_answer(trigger, example):
    card = build_quick_memory_card(MemoryAgentInput(
        level="cet4", word="access", meaning="释" * 400,
        example=example, example_translation="译", trigger=trigger,
    ))
    assert card.source == "quick_fallback"
    assert len(card.memory_hook_zh) <= 240
    assert card.cloze_en.count("_____") == 1
    assert "access" not in card.cloze_en.lower()


@pytest.mark.asyncio
async def test_invalid_ai_results_fall_back_after_bounded_retries(monkeypatch):
    calls = []

    class FakeClient:
        async def stream(self, messages, system):
            calls.append(messages)
            yield "not valid JSON"

    monkeypatch.setattr(memory_agent, "get_llm_client", lambda: FakeClient())
    card = await generate_memory_card(MemoryAgentInput(
        level="cet4", word="access", meaning="访问", trigger="forgotten",
    ))
    assert len(calls) == 2
    assert card.source == "quick_fallback"


@pytest.mark.asyncio
async def test_agent_validates_structured_ai_output(monkeypatch):
    response = {
        "strategy": "contrast",
        "strategy_label": "重点辨析",
        "memory_hook_zh": "把 access 放进访问资源的具体动作里进行记忆。",
        "contrast_word": "assess",
        "contrast_note_zh": "access 表示访问或获取，assess 表示评估。",
        "context_en": "Students can access the library online.",
        "context_zh": "学生可以在线访问图书馆。",
        "cloze_en": "Students can _____ the library online.",
        "recall_prompt_zh": "想一想这里需要的是访问还是评估。",
    }

    class FakeClient:
        async def stream(self, messages, system):
            yield json.dumps(response, ensure_ascii=False)

    monkeypatch.setattr(memory_agent, "get_llm_client", lambda: FakeClient())
    card = await generate_memory_card(
        MemoryAgentInput(
            level="cet4",
            word="access",
            meaning="访问；获取",
            trigger="marked",
        )
    )

    assert card.source == "ai"
    assert card.contrast_word == "assess"
    assert card.word == "access"


@pytest.mark.asyncio
async def test_memory_agent_route_exposes_one_small_validated_interface(monkeypatch):
    expected = build_quick_memory_card(
        MemoryAgentInput(
            level="cet6",
            word="sustainable",
            meaning="可持续的",
            trigger="manual",
        )
    )

    async def fake_generate(request):
        assert request.level == "cet6"
        return expected

    monkeypatch.setattr(api_module, "generate_memory_card", fake_generate)
    app = FastAPI()
    app.include_router(router, prefix="/api")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/vocab/memory-agent",
            json={
                "level": "cet6",
                "word": "sustainable",
                "meaning": "可持续的",
                "trigger": "manual",
            },
        )

    assert response.status_code == 200
    assert response.json()["word"] == "sustainable"
    assert response.json()["source"] == "quick_fallback"
