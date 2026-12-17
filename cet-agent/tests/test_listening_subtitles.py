import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from backend.api.listening_practice import router
from backend.db.session import get_session
from backend.listening import subtitles as service
from backend.listening.evidence import sentences


@pytest.fixture(autouse=True)
def clear_cache():
    service._cache.clear()
    yield
    service._cache.clear()


@pytest.mark.parametrize('rows', [[], [{'id': 1, 'zh': '译文'}, {'id': 1, 'zh': '重复'}],
    [{'id': 9, 'zh': '猜测内容'}], [{'id': True, 'zh': '错误编号'}], [{'id': 1, 'zh': 'English only'}]])
def test_rejects_missing_wrong_or_untranslated_sentences(rows):
    with pytest.raises(ValueError):
        service.validate_translations(json.dumps({'translations': rows}), sentences('Hello.'))


@pytest.mark.asyncio
async def test_caches_validated_source_and_invalidates_changed_transcript(monkeypatch):
    calls = []
    class Client:
        async def stream(self, *, messages, system):
            batch = json.loads(messages[0]['content'])
            calls.append(batch)
            yield json.dumps({'translations': [{'id': row['id'], 'zh': '这是对应的中文译文。'} for row in batch]})
    monkeypatch.setattr(service, 'get_llm_client', Client)
    first = await service.translated_subtitles('M: 😀 Hello.\nW: Welcome.')
    second = await service.translated_subtitles('M: 😀 Hello.\nW: Welcome.')
    assert first['cached'] is False and second['cached'] is True
    assert len(calls) == 1
    assert first['sentences'][1]['start'] == 16  # JS UTF-16 offset, including the emoji surrogate pair.
    assert first['sentences'][0]['en'] == '😀 Hello.'
    third = await service.translated_subtitles('M: A new sentence.')
    assert len(calls) == 2 and third['transcript_hash'] != first['transcript_hash']


@pytest.mark.asyncio
async def test_partial_output_is_never_cached(monkeypatch):
    class Client:
        async def stream(self, **kwargs):
            yield '{"translations":[]}'
    monkeypatch.setattr(service, 'get_llm_client', Client)
    with pytest.raises(ValueError):
        await service.translated_subtitles('Original sentence.')
    assert not service._cache


@pytest.mark.asyncio
async def test_batches_keep_all_original_ids(monkeypatch):
    batches = []
    class Client:
        async def stream(self, *, messages, system):
            batch = json.loads(messages[0]['content']); batches.append(batch)
            yield json.dumps({'translations': [{'id': row['id'], 'zh': '完整译文。'} for row in reversed(batch)]})
    monkeypatch.setattr(service, 'get_llm_client', Client)
    result = await service.translated_subtitles(' '.join(f'Item {index} ends here.' for index in range(14)))
    assert [len(batch) for batch in batches] == [12, 2]
    assert [row['id'] for row in result['sentences']] == list(range(1, 15))


@pytest.mark.asyncio
async def test_api_uses_stored_transcript_and_explicit_source(monkeypatch):
    app = FastAPI(); app.include_router(router, prefix='/api')
    async def session(): yield object()
    app.dependency_overrides[get_session] = session
    material = AsyncMock(return_value=(SimpleNamespace(transcript='Stored original.'), []))
    translated = AsyncMock(return_value={'sentences': [], 'cached': False})
    monkeypatch.setattr('backend.api.listening_practice.material', material)
    monkeypatch.setattr(service, 'translated_subtitles', translated)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        response = await client.post('/api/listening/subtitles', json={'source': 'ai', 'passage_id': 7})
        assert response.status_code == 200
        assert response.json()['source'] == 'ai' and response.json()['passage_id'] == 7
        translated.assert_awaited_once_with('Stored original.')
        assert material.await_args.args[1:] == ('ai', 7)
        translated.side_effect = RuntimeError('provider credentials or internal error')
        failed = await client.post('/api/listening/subtitles', json={'source': 'exam', 'passage_id': 7})
        assert failed.status_code == 502 and 'credentials' not in failed.text

