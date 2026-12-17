import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api.profile import router
from backend.db.models import (Base, ListeningAttempt, ListeningCoach, ReadingAttempt,
                               ReadingDiagnosis, WritingDiagnosis, Book, Word, ReviewEvent)
from backend.db.session import get_session
from backend.profile import build_profile


@pytest.fixture
async def db():
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


def reading(id, material, *, age=0, level='cet4', correct=False, user=1):
    return ReadingAttempt(id=id, user_id=user, exercise_id=material, payload_json='{}',
        result_json=json.dumps({'level': level, 'source': 'ai', 'exercise_type': 'careful_reading',
            'assistance': 'none',
            'questions': [{'q_no': 46, 'is_correct': correct, 'answer': 'SECRET', 'ability_tags': ['detail', 'detail']}]}),
        created_at=datetime.now(UTC) - timedelta(days=age))


def listening(id, material, viewed=False, correct=True):
    return ListeningAttempt(id=id, source='ai', passage_id=material, payload_json='{}',
        result_json=json.dumps({'level': 'cet4', 'source': 'ai', 'section': 'news', 'script_viewed': viewed,
                               'questions': [{'q_no': 1, 'is_correct': correct}]}))


@pytest.mark.asyncio
async def test_empty_profile_has_no_inferred_weakness(db):
    profile = await build_profile(db, 'cet4', 90)
    assert profile['performances'] == profile['observations'] == []
    assert profile['vocabulary']['reviews'] == 0


@pytest.mark.asyncio
async def test_first_exposure_precedes_window_and_levels_are_separate(db):
    db.add_all([reading('old', 1, age=100), reading('retry', 1, correct=True),
                reading('new', 2), reading('six', 3, level='cet6'), reading('other-user', 4, user=2)])
    await db.commit()
    result = await build_profile(db, 'cet4', 90)
    assert result['attempt_counts']['reading']['first'] == 1
    assert result['attempt_counts']['reading']['repeated'] == 1
    assert len(result['performances']) == 3  # overall, type, deduplicated tag
    assert all(p['total'] == 1 and p['correct'] == 0 and p['status'] == 'limited' for p in result['performances'])
    assert 'SECRET' not in json.dumps(result)
    assert (await build_profile(db, 'cet6', 90))['performances'][0]['total'] == 1


@pytest.mark.asyncio
async def test_assistance_unknown_conditions_and_ungraded_questions(db):
    db.add_all([listening('first', 1), listening('assisted', 2, True),
                listening('unknown', 3, None), listening('ungraded', 4, False, None)])
    await db.commit()
    result = await build_profile(db, 'cet4', 90)
    assert result['attempt_counts']['listening'] == dict(first=1, repeated=0, assisted=1,
                                                         unknown_condition=1, ungraded=1)
    assert result['performances']
    assert all(p['total'] == 1 and p['correct'] == 1 for p in result['performances'])


@pytest.mark.asyncio
async def test_only_revealed_diagnostic_observations_without_private_fields(db):
    db.add_all([reading('visible', 1), reading('hidden', 2), reading('skip', 3), listening('audio', 1)])
    await db.flush()
    for id, cause, revealed in [('visible', 'evidence_helped', True), ('hidden', 'unresolved', False), ('skip', 'skipped', True)]:
        db.add(ReadingDiagnosis(attempt_id=id, data_json=json.dumps({'cause': cause, 'revealed': revealed, 'stage': 'completed', 'answer': 'SECRET'})))
    db.add(ListeningCoach(attempt_id='audio', data_json=json.dumps({'cause': 'audio_text_gap', 'revealed': True, 'stage': 'completed'})))
    await db.commit()
    result = await build_profile(db, 'cet4', 90)
    assert len(result['observations']) == 2
    assert {o['evidence_ids'][0] for o in result['observations']} == {'visible', 'audio'}
    assert 'SECRET' not in json.dumps(result)


@pytest.mark.asyncio
async def test_writing_deduplicates_essays_and_does_not_promote_stylistic_advice(db):
    for id, age in [('old', 2), ('new', 1)]:
        db.add(WritingDiagnosis(id=id, level='CET-4', created_at=datetime.now(UTC)-timedelta(days=age),
            snapshot_json=json.dumps({'topic': 'Home', 'essay': 'I go home.', 'groups': {
                'language': [{'quote': 'I go', 'explanation': 'Check tense'}],
                'task': [{'quote': 'invented'}], 'suggestion': [{'quote': 'home'}]}})))
    await db.commit()
    result = await build_profile(db, 'cet4', 90)
    assert result['writing_count'] == 1
    assert len(result['observations']) == 1
    assert result['observations'][0]['kind'] == 'review_candidate'
    assert result['observations'][0]['evidence_ids'] == ['new']


@pytest.mark.asyncio
async def test_vocab_uses_review_events_and_filters_book(db):
    db.add_all([Book(id=1, code='cet4', name_zh='四级'), Book(id=2, code='cet6', name_zh='六级')])
    await db.flush()
    db.add_all([Word(id=i, book_id=i, list_no=1, index_in_list=1, en='word', zh='词', zh_full='词') for i in (1, 2)])
    await db.flush()
    db.add_all([ReviewEvent(user_id=1, word_id=1, remembered=0), ReviewEvent(user_id=1, word_id=1, remembered=1), ReviewEvent(user_id=1, word_id=2, remembered=1)])
    await db.commit()
    assert (await build_profile(db, 'cet4', 90))['vocabulary'] == dict(reviews=2, words=1, remembered=1)


@pytest.mark.asyncio
async def test_settings_validation_conflicts_and_persistence(db):
    app = FastAPI()
    app.include_router(router, prefix='/api')
    async def dependency():
        yield db
    app.dependency_overrides[get_session] = dependency
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        initial = (await client.get('/api/profile/settings')).json()
        assert initial['source'] == 'default' and initial['version'] == 0
        data = {**initial['settings'], 'version': 0, 'target_level': 'cet6'}
        assert (await client.put('/api/profile/settings', json=data)).status_code == 200
        assert (await client.put('/api/profile/settings', json=data)).status_code == 409
        data['version'] = 1
        data['daily_minutes'] = 45
        saved = (await client.put('/api/profile/settings', json=data)).json()
        assert saved['version'] == 2
        assert (await client.put('/api/profile/settings', json=data)).status_code == 409
        assert (await client.get('/api/profile/settings')).json()['settings']['daily_minutes'] == 45
        assert (await client.put('/api/profile/settings', json={**data, 'daily_minutes': 0})).status_code == 422
        assert (await client.get('/api/profile?level=other')).status_code == 422
        assert (await client.get('/api/profile?days=0')).status_code == 422
        assert (await client.get('/api/profile')).status_code == 200
