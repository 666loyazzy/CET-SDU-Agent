from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend.api import writing
from backend.writing.schemas import TransitionFeedback, TransitionInput


def topic(**fields):
    return TransitionInput.model_validate({
        "level": "CET-6", "topic": "Should students rely on AI?", "slot": "主题",
        "phrase": "critical thinking", "form": "名词短语",
        "contexts": ["We value 【critical thinking】.", "【Critical thinking】 matters."],
        **fields,
    })


@pytest.mark.parametrize("fields", [
    {"contexts": []}, {"phrase": "different text"},
    {"contexts": ["One 【critical thinking】 example", "no mark"]},
    {"contexts": ["【critical thinking】"] * 4},
])
def test_check_target_required_in_every_use(fields):
    with pytest.raises(ValidationError):
        topic(**fields)


@pytest.mark.parametrize("passed,category,suggestion", [
    (True, "主谓一致", ""), (False, "通过", ""), (True, "通过", "replace this"), ("true", "通过", ""),
])
def test_reject_inconsistent_approval(passed, category, suggestion):
    with pytest.raises(ValidationError):
        TransitionFeedback(passed=passed, category=category, advice="请复核", suggestion=suggestion)


@pytest.mark.asyncio
async def test_no_key_no_approval(monkeypatch):
    monkeypatch.setattr(writing, "settings", SimpleNamespace(text_model=lambda *args: SimpleNamespace(api_key="")))
    with pytest.raises(HTTPException) as caught:
        await writing.check_transition(topic())
    assert caught.value.status_code == 503


@pytest.mark.asyncio
async def test_check_uses_all_contexts_and_closes_client(monkeypatch):
    from unittest.mock import AsyncMock

    answer = {"passed": True, "category": "通过", "advice": "名词短语符合两处句型。", "suggestion": ""}
    runner = SimpleNamespace(check_transition=AsyncMock(return_value=answer), client=SimpleNamespace(close=AsyncMock()))
    monkeypatch.setattr(writing, "settings", SimpleNamespace(
        text_model=lambda *args: SimpleNamespace(api_key=True, model="deepseek-flash")
    ))
    monkeypatch.setattr(writing, "DeepSeekWritingRunner", lambda **kwargs: runner)
    data = topic()
    assert await writing.check_transition(data) == answer
    runner.check_transition.assert_awaited_once_with(data.model_dump(exclude={"model"}))
    runner.client.close.assert_awaited_once()
