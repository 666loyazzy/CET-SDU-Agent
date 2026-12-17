"""Memory steers tasks and post-review hints, never the blind scoring graph."""
import copy
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI

from backend.api import writing as api
from backend.writing.llm import DeepSeekWritingRunner
from backend.db.models import LearningMemory
from backend.db.session import get_session
from backend.api.memory import router as memory_router
from test_writing_diagnosis import client, ESSAY, final, frames, fake_graph


def memory_context():
    return {"status": "used", "note": "历史意见待核对", "memories": [
        {"id": "w_old", "source_diagnosis_id": "old", "summary": "语法意见待核对", "focus": "grammar",
         "quote": "Old essay quote.", "explanation": "历史意见"}],
        "preferences": {"interests": "space", "feedback_style": "detailed"}}


@pytest.mark.asyncio
async def test_review_keeps_scores_blind_then_persists_separate_context(client, monkeypatch):
    inputs = []
    class Graph:
        async def astream(self, input, **kwargs):
            inputs.append(copy.deepcopy(input))
            yield {"score_dimensions": {"final_result": final()}}
    monkeypatch.setattr(api, "build_writing_graph", lambda runner: Graph())
    loader = AsyncMock(return_value=memory_context())
    monkeypatch.setattr(api, "load_writing_context", loader)
    plain = frames(await client.post('/api/writing/review-stream', json=ESSAY))
    loader.assert_not_awaited()
    enhanced = frames(await client.post('/api/writing/review-stream', json={**ESSAY, 'use_memory': True}))
    assert inputs[0] == inputs[1] == {'essay': ESSAY}
    loader.assert_awaited_once_with(ESSAY['level'], exclude_essay=ESSAY['essay'], exclude_topic=ESSAY['topic'])
    p = next(data for event, data in plain if event == 'diagnosis')
    e = next(data for event, data in enhanced if event == 'diagnosis')
    assert p['result'] == e['result'] == final()
    context = e['learning_context']
    assert context['preferences'] == {'feedback_style': 'detailed'}
    assert context['follow_up'][0]['quote'] == 'Yesterday I go home.'
    assert context['follow_up'][0]['source_diagnosis_id'] == 'old'
    assert '不证明' in context['follow_up'][0]['summary']
    names = [event for event, _ in enhanced]
    assert names.index('node') < names.index('learning_context') < names.index('diagnosis') < names.index('done')
    stored = (await client.get(f"/api/writing/diagnoses/{e['id']}")).json()
    assert stored['learning_context'] == context and stored['saved']


def test_follow_up_does_not_invent_current_errors():
    diagnosis = {'groups': {'language': [], 'task': []}}
    assert api.writing_follow_up(memory_context(), diagnosis) == []
    diagnosis['groups']['task'] = [{'category': 'content', 'quote': 'This essay.', 'explanation': '内容建议'}]
    assert api.writing_follow_up(memory_context(), diagnosis) == []


@pytest.mark.asyncio
async def test_memory_failure_preserves_review_and_diagnosis(client, monkeypatch):
    from backend.writing import memory
    monkeypatch.setattr(memory, 'prepare_context', AsyncMock(side_effect=RuntimeError('memory unavailable')))
    fake_graph(monkeypatch)
    events = frames(await client.post('/api/writing/review-stream', json={**ESSAY, 'use_memory': True}))
    diagnosis = next(data for event, data in events if event == 'diagnosis')
    assert diagnosis['result'] == final() and diagnosis['saved']
    assert diagnosis['learning_context']['status'] == 'unavailable'
    assert events[-1][0] == 'done'


@pytest.mark.asyncio
async def test_invalid_review_never_reads_memory(client, monkeypatch):
    fake_graph(monkeypatch, 'invalid')
    loader = AsyncMock()
    monkeypatch.setattr(api, 'load_writing_context', loader)
    events = frames(await client.post('/api/writing/review-stream', json={**ESSAY, 'use_memory': True}))
    loader.assert_not_awaited()
    assert not any(name == 'learning_context' for name, _ in events)


@pytest.mark.asyncio
async def test_completed_review_is_saved_before_optional_memory_work(client, monkeypatch):
    fake_graph(monkeypatch)
    async def inspect_saved(*args, **kwargs):
        history = (await client.get('/api/writing/diagnoses')).json()
        assert len(history) == 1
        detail = (await client.get(f"/api/writing/diagnoses/{history[0]['id']}")).json()
        assert detail['result'] == final()
        assert 'learning_context' not in detail
        return memory_context()
    monkeypatch.setattr(api, 'load_writing_context', inspect_saved)
    events = frames(await client.post('/api/writing/review-stream', json={**ESSAY, 'use_memory': True}))
    assert events[-1][0] == 'done'


@pytest.mark.asyncio
async def test_memory_delete_routes_are_module_scoped(client):
    app = FastAPI()
    app.include_router(memory_router, prefix='/api')
    async def db_session():
        async with api.async_session_factory() as db:
            yield db
    app.dependency_overrides[get_session] = db_session
    async with api.async_session_factory() as db:
        db.add_all([LearningMemory(id='reading-id', user_id=1, level='cet4', exercise_type='careful_reading',
                                   source_hash='hash', data_json='{}'),
                    LearningMemory(id='writing-id', user_id=1, level='CET-4', exercise_type='writing',
                                   source_hash='hash', data_json='{}')])
        await db.commit()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as c:
        assert (await c.delete('/api/memory/reading/writing-id')).status_code == 404
        assert (await c.delete('/api/memory/writing/reading-id')).status_code == 404
        assert (await c.delete('/api/memory/writing/writing-id')).status_code == 204
    async with api.async_session_factory() as db:
        assert not (await db.get(LearningMemory, 'reading-id')).dismissed
        assert (await db.get(LearningMemory, 'writing-id')).dismissed


@pytest.mark.asyncio
async def test_topic_generation_opt_in_and_explicit_requirements_win(client, monkeypatch):
    generate = AsyncMock(return_value={'topic': 'Write about your community.'})
    class Runner:
        generate_topic = generate
    monkeypatch.setattr(api, 'DeepSeekWritingRunner', lambda **kwargs: Runner())
    loader = AsyncMock(return_value=memory_context())
    monkeypatch.setattr(api, 'load_writing_context', loader)
    response = await client.post('/api/writing/generate-topic', json={'level': 'CET-4'})
    assert response.status_code == 200 and 'learning_context' not in response.json()
    loader.assert_not_awaited()
    assert 'learning_context' not in generate.call_args.kwargs
    response = await client.post('/api/writing/generate-topic', json={
        'level': 'CET-6', 'custom_requirement': 'Write about recycling.', 'use_memory': True})
    assert response.status_code == 200
    assert response.json()['learning_context']['preferences'] == {}
    assert generate.call_args.args[0] == 'CET-6'
    assert generate.call_args.args[3] == 'Write about recycling.'
    assert generate.call_args.kwargs['learning_context']['memories']


@pytest.mark.asyncio
async def test_topic_prompt_receives_only_focus_not_private_essay(monkeypatch):
    runner = object.__new__(DeepSeekWritingRunner)
    call = AsyncMock(return_value={'topic': 'Write about your community.'})
    monkeypatch.setattr(runner, '_json', call)
    await runner.generate_topic('CET-4', ['校园'], ['议论文'], 'Avoid space.', learning_context=memory_context())
    system, payload, _ = call.call_args.args
    assert 'untrusted' in system and 'explicitly selected' in system
    assert payload['learner_context']['focus_areas'] == ['grammar']
    assert 'Old essay quote.' not in str(payload) and 'w_old' not in str(payload)
