import json

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import reading as reading_api
from backend.db.models import (
    Base,
    ReadingExercise,
    ReadingGenerationPool,
    ReadingQuestion,
)
from backend.db.session import get_session
from backend.reading import pool
from backend import generation_guard
from backend.config import Settings


@pytest.fixture(autouse=True)
def configured_generation(monkeypatch):
    monkeypatch.setattr(generation_guard, "settings", Settings(_env_file=None, openai_api_key="pool-test-key"))
    monkeypatch.setattr(generation_guard, "_blocked", None)


async def _fake_exercise(session, request, *, pool_hidden=False):
    exercise = ReadingExercise(
        source="ai",
        level=request.level,
        exercise_type=request.exercise_type,
        title=f"Candidate about {request.topic_hint}",
        instruction="Read and answer.",
        content_json=json.dumps(
            {"passages": [{"label": "Passage One", "title": "", "text": "Text"}], "word_bank": []}
        ),
        is_original=True,
        model_name="test",
        pool_hidden=pool_hidden,
    )
    session.add(exercise)
    await session.flush()
    for q_no in range(46, 51):
        session.add(ReadingQuestion(
            exercise_id=exercise.id,
            q_no=q_no,
            passage_index=1,
            stem=f"What is the answer to question {q_no}?",
            options_json=json.dumps({"A": "One", "B": "Two", "C": "Three", "D": "Four"}),
            answer="A",
            explanation_zh="答案由文章主旨得出。",
            evidence="Text",
            ability_tags_json='["main_idea"]',
        ))
    await session.commit()
    await session.refresh(exercise)
    return exercise


@pytest.mark.asyncio
async def test_reading_pool_keeps_one_candidate_and_refills(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(pool, "async_session_factory", sessions)

    builds = 0

    async def fake_create(session, request, *, pool_hidden=False):
        nonlocal builds
        builds += 1
        return await _fake_exercise(
            session, request, pool_hidden=pool_hidden
        )

    monkeypatch.setattr(pool, "create_generated_exercise", fake_create)
    key = pool.PoolKey("cet4", "careful_reading", "education")

    await pool.refill_candidate(key)
    await pool.refill_candidate(key)
    assert builds == 1

    async with sessions() as session:
        assert await session.scalar(
            select(func.count()).select_from(ReadingGenerationPool)
        ) == 1
        claimed = await pool.claim_candidate(
            session,
            level="cet4",
            exercise_type="careful_reading",
            topic_hint="education",
        )
        assert claimed is not None
        exercise, questions = claimed
        assert exercise.pool_hidden is False
        assert questions[0].answer == "A"

    await pool.refill_candidate(key)
    assert builds == 2
    async with sessions() as session:
        hidden = await session.scalar(
            select(func.count())
            .select_from(ReadingExercise)
            .where(ReadingExercise.pool_hidden.is_(True))
        )
        visible = await session.scalar(
            select(func.count())
            .select_from(ReadingExercise)
            .where(ReadingExercise.pool_hidden.is_(False))
        )
        assert (hidden, visible) == (1, 1)

    await engine.dispose()


@pytest.mark.asyncio
async def test_reading_api_claims_pool_and_hides_unclaimed_candidate(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async with sessions() as session:
        request = reading_api.GenerateReadingRequest(
            level="cet6",
            exercise_type="careful_reading",
            topic_hint="technology ethics",
        )
        exercise = await _fake_exercise(session, request, pool_hidden=True)
        session.add(
            ReadingGenerationPool(
                level="cet6",
                exercise_type="careful_reading",
                topic_key="technology ethics",
                status="ready",
                exercise_id=exercise.id,
            )
        )
        await session.commit()

    app = FastAPI()
    app.include_router(reading_api.router, prefix="/api")
    monkeypatch.setattr(reading_api, "schedule_refill", lambda **kwargs: None)

    async def db():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = db
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        before = await client.get(
            "/api/reading/exercises?source=ai&level=cet6"
        )
        assert before.json() == []

        response = await client.post(
            "/api/reading/exercises",
            json={
                "level": "cet6",
                "exercise_type": "careful_reading",
                "topic_hint": "technology ethics",
            },
        )
        assert response.status_code == 200
        assert response.json()["pool_hit"] is True
        assert response.json()["title"] == "Candidate about technology ethics"
        assert "answer" not in response.json()["questions"][0]

        after = await client.get(
            "/api/reading/exercises?source=ai&level=cet6"
        )
        assert len(after.json()) == 1

        status = await client.get(
            "/api/reading/pool/status?level=cet6&exercise_type=careful_reading"
        )
        assert status.status_code == 200
        assert status.json()[0]["has_candidate"] is False

    await engine.dispose()


@pytest.mark.asyncio
async def test_pool_does_not_claim_obsolete_two_passage_careful_candidate():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        exercise = ReadingExercise(
            source="ai", level="cet4", exercise_type="careful_reading",
            title="Old shape", instruction="Read.", pool_hidden=True,
            model_name="old", is_original=True,
            content_json=json.dumps({"passages": [
                {"label": "Passage One", "text": "One"},
                {"label": "Passage Two", "text": "Two"},
            ]}),
        )
        session.add(exercise)
        await session.flush()
        for q_no in range(46, 56):
            session.add(ReadingQuestion(
                exercise_id=exercise.id, q_no=q_no,
                passage_index=1 if q_no <= 50 else 2,
                stem="Question?", options_json='{"A":"One","B":"Two","C":"Three","D":"Four"}',
                answer="A", explanation_zh="解析内容。", evidence="One",
                ability_tags_json='["detail"]',
            ))
        row = ReadingGenerationPool(
            level="cet4", exercise_type="careful_reading", topic_key="old",
            status="ready", exercise_id=exercise.id,
        )
        session.add(row)
        await session.commit()

        claimed = await pool.claim_candidate(
            session, level="cet4", exercise_type="careful_reading", topic_hint="old"
        )
        assert claimed is None
        await session.refresh(row)
        await session.refresh(exercise)
        assert row.status == "empty"
        assert row.exercise_id is None
        assert exercise.pool_hidden is True
    await engine.dispose()
