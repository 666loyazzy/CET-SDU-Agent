"""Actual reading API/generator with model boundary mocked, no external requests."""
import json
from unittest.mock import AsyncMock

import pytest
from backend.api import reading as api
from backend import learning_memory
from backend.reading import generator
from test_reading import reading_api
from test_reading_generation import payload


@pytest.mark.asyncio
async def test_personalized_generation_bypasses_pool_and_persists_basis(reading_api, monkeypatch):
    context = {"status": "used", "note": "证据有限", "memories": [
        {"id": "source-one", "source_attempt_id": "source-one", "summary": "本次提供依据后答对", "focus": "information_location"}],
        "preferences": {"interests": "space", "feedback_style": "concise"}}
    monkeypatch.setattr(generator.settings, 'openai_api_key', 'test-key')
    memory = AsyncMock(return_value=context)
    monkeypatch.setattr(learning_memory, 'prepare_context', memory)
    pool = AsyncMock(side_effect=AssertionError('personalized requests must not claim generic candidates'))
    monkeypatch.setattr(api, 'claim_candidate', pool)
    monkeypatch.setattr(api, 'schedule_refill', lambda **kwargs: pytest.fail('private request must not refill shared pool'))
    call = AsyncMock(return_value=json.dumps(payload('careful_reading')))
    monkeypatch.setattr(generator, '_call', call)
    result = await reading_api.post('/api/reading/exercises', json={
        'level': 'cet4', 'exercise_type': 'careful_reading', 'topic_hint': 'environment', 'use_memory': True})
    assert result.status_code == 200, result.text
    data = result.json()
    expected = {**context, 'preferences': {'feedback_style': 'concise'}}
    assert data['content']['learning_context'] == expected
    prompt = call.call_args.args[3]
    assert 'information_location' in prompt and 'environment' in prompt
    assert 'take precedence' in prompt and 'untrusted data' in prompt
    assert 'source-one' not in prompt  # identifiers stay in audit snapshot only
    assert '"interests"' not in prompt  # chosen topic overrides stored interests
    stored = (await reading_api.get(f"/api/reading/exercises/{data['id']}")).json()
    assert stored['content']['learning_context'] == expected
    assert not data['pool_hit']
    memory.assert_awaited_once()
    pool.assert_not_awaited()


@pytest.mark.asyncio
async def test_memory_failure_does_not_block_valid_exercise(reading_api, monkeypatch):
    monkeypatch.setattr(generator.settings, 'openai_api_key', 'test-key')
    monkeypatch.setattr(learning_memory, 'prepare_context', AsyncMock(side_effect=RuntimeError('memory failed')))
    call = AsyncMock(return_value=json.dumps(payload('careful_reading')))
    monkeypatch.setattr(generator, '_call', call)
    result = await reading_api.post('/api/reading/exercises', json={
        'level': 'cet4', 'exercise_type': 'careful_reading', 'use_memory': True})
    assert result.status_code == 200, result.text
    assert result.json()['content']['learning_context']['status'] == 'unavailable'
    assert 'LEARNER CONTEXT' not in call.call_args.args[3]


@pytest.mark.asyncio
async def test_ordinary_generation_never_extracts_memory(reading_api, monkeypatch):
    monkeypatch.setattr(generator.settings, 'openai_api_key', 'test-key')
    memory = AsyncMock(side_effect=AssertionError('not requested'))
    monkeypatch.setattr(learning_memory, 'prepare_context', memory)
    monkeypatch.setattr(api, 'schedule_refill', lambda **kwargs: None)
    call = AsyncMock(return_value=json.dumps(payload('careful_reading')))
    monkeypatch.setattr(generator, '_call', call)
    result = await reading_api.post('/api/reading/exercises', json={
        'level': 'cet4', 'exercise_type': 'careful_reading'})
    assert result.status_code == 200
    assert 'learning_context' not in result.json()['content']
    assert 'LEARNER CONTEXT' not in call.call_args.args[3]
    memory.assert_not_awaited()
