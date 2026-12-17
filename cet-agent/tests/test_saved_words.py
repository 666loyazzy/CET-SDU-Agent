import json

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import backend.api.saved_words as saved_words_module
from backend.api.saved_words import router
from backend.db.models import Base, ReadingAttempt, ReadingExercise, User
from backend.db.session import get_session
from backend.vocab.story import GeneratedSavedWordStory


@pytest.fixture
async def saved_words_api():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        session.add(User(id=1, name="test"))
        exercise = ReadingExercise(
            source="exam",
            level="cet4",
            exercise_type="careful_reading",
            title="Shared vocabulary",
            instruction="Read and answer.",
            content_json=json.dumps({"passages": [{"label": "One", "text": "A sustainable choice."}]}),
            exam_year=2026,
            is_original=False,
        )
        session.add(exercise)
        await session.flush()
        session.add(
            ReadingAttempt(
                id="reading-test-1001",
                user_id=1,
                exercise_id=exercise.id,
                payload_json="{}",
                result_json="{}",
                duration_ms=1000,
            )
        )
        await session.commit()
        exercise_id = exercise.id

    app = FastAPI()
    app.include_router(router, prefix="/api")

    async def db():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = db
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client, exercise_id
    await engine.dispose()


@pytest.mark.asyncio
async def test_reading_word_joins_shared_library_after_submission(saved_words_api):
    client, exercise_id = saved_words_api
    payload = {
        "level": "cet4",
        "word": "sustainable",
        "meaning": "可持续的",
        "example": "A sustainable choice can reduce waste.",
        "example_translation": "可持续的选择可以减少浪费。",
        "source_module": "reading",
        "source_type": "exam",
        "source_id": exercise_id,
        "attempt_id": "reading-test-1001",
    }
    created = await client.post("/api/saved-words", json=payload)
    assert created.status_code == 200
    assert created.json()["already_saved"] is False
    assert created.json()["source_module"] == "reading"

    listed = (await client.get("/api/saved-words?level=cet4")).json()
    assert [(item["word"], item["source_module"]) for item in listed] == [
        ("sustainable", "reading")
    ]

    # The same level/word is global: a later listening save is a duplicate,
    # not a second module-specific record.
    duplicate = await client.post(
        "/api/saved-words",
        json={
            **payload,
            "source_module": "listening",
            "source_type": "ai",
            "source_id": 99,
            "attempt_id": None,
        },
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["already_saved"] is True
    assert len((await client.get("/api/saved-words?level=cet4")).json()) == 1

    deleted = await client.delete(f"/api/saved-words/{created.json()['id']}")
    assert deleted.status_code == 204
    assert (await client.get("/api/saved-words?level=cet4")).json() == []
    assert (await client.delete(f"/api/saved-words/{created.json()['id']}")).status_code == 404


@pytest.mark.asyncio
async def test_reading_word_requires_matching_attempt(saved_words_api):
    client, exercise_id = saved_words_api
    response = await client.post(
        "/api/saved-words",
        json={
            "level": "cet4",
            "word": "context",
            "meaning": "语境",
            "example": "Context helps readers understand a word.",
            "source_module": "reading",
            "source_type": "exam",
            "source_id": exercise_id,
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "阅读题提交后才能收藏生词"


@pytest.mark.asyncio
async def test_user_can_manually_add_a_word_to_the_selected_level(saved_words_api):
    client, _ = saved_words_api
    response = await client.post(
        "/api/saved-words",
        json={
            "level": "cet6",
            "word": "Resilient",
            "meaning": "有韧性的；能恢复的",
            "source_module": "manual",
            "source_type": "manual",
            "source_id": 0,
        },
    )
    assert response.status_code == 200
    assert response.json()["word"] == "resilient"
    assert response.json()["source_module"] == "manual"
    assert response.json()["example"] == "I want to remember the word resilient."
    assert (await client.get("/api/saved-words?level=cet4")).json() == []
    assert len((await client.get("/api/saved-words?level=cet6")).json()) == 1


@pytest.mark.asyncio
async def test_saved_words_generate_short_context_story(saved_words_api, monkeypatch):
    client, exercise_id = saved_words_api
    first = await client.post(
        "/api/saved-words",
        json={
            "level": "cet4",
            "word": "sustainable",
            "meaning": "可持续的",
            "example": "A sustainable choice can reduce waste.",
            "example_translation": "可持续的选择可以减少浪费。",
            "source_module": "reading",
            "source_type": "exam",
            "source_id": exercise_id,
            "attempt_id": "reading-test-1001",
        },
    )
    second = await client.post(
        "/api/saved-words",
        json={
            "level": "cet4",
            "word": "context",
            "meaning": "语境",
            "example": "Context makes an unfamiliar word easier to understand.",
            "source_module": "listening",
            "source_type": "ai",
            "source_id": 9,
        },
    )
    captured = {}

    monkeypatch.setattr(saved_words_module, "choose_story_theme", lambda: "technology")
    monkeypatch.setattr(
        saved_words_module,
        "sample",
        lambda population, k: list(reversed(population))[:k],
    )

    async def fake_generate(*, level, theme, seeds):
        captured.update(level=level, theme=theme, words=[seed.word for seed in seeds])
        return GeneratedSavedWordStory(
            title="A Greener Block",
            theme=theme,
            theme_label="科技想象",
            story=(
                "A sustainable plan gave the neighborhood a clearer context for change. "
                "Residents shared tools, reduced waste, and explained each decision to visitors."
            ),
            used_words=[seed.word for seed in seeds],
            word_count=22,
            generation_source="ai",
        )

    monkeypatch.setattr(saved_words_module, "generate_saved_word_story", fake_generate)
    response = await client.post(
        "/api/saved-words/story",
        json={
            "level": "cet4",
            "word_ids": [],
        },
    )
    assert response.status_code == 200
    assert captured == {
        "level": "cet4",
        "theme": "technology",
        "words": ["context", "sustainable"],
    }
    assert response.json()["used_words"] == ["context", "sustainable"]
    assert response.json()["generation_source"] == "ai"


@pytest.mark.asyncio
async def test_saved_word_story_rejects_words_from_another_level(saved_words_api):
    client, _ = saved_words_api
    created = await client.post(
        "/api/saved-words",
        json={
            "level": "cet4",
            "word": "context",
            "meaning": "语境",
            "example": "Context helps readers understand a word.",
            "source_module": "listening",
            "source_type": "ai",
            "source_id": 9,
        },
    )
    response = await client.post(
        "/api/saved-words/story",
        json={"level": "cet6", "word_ids": [created.json()["id"]]},
    )
    assert response.status_code == 404
