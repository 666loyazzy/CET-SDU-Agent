import json

import httpx
import pytest
from fastapi import FastAPI
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api.reading import router
from backend.db.models import Base, ReadingExercise, ReadingQuestion
from backend.db.session import get_session
from backend.reading.schemas import (
    GeneratedReadingExercise,
    validate_passage_word_counts,
)
from backend.reading.generator import build_generation_prompt, normalize_generation_payload


@pytest.fixture
async def reading_api():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        exercise = ReadingExercise(
            source="exam",
            level="cet4",
            exercise_type="careful_reading",
            title="Test Passage",
            instruction="Read and answer.",
            content_json=json.dumps({"passages": [{"label": "Passage One", "text": "The service is exclusively for registered members. Visitors can read the public notice."}, {"label": "Passage Two", "text": "The library is exclusively for registered students. Visitors can read the public notice."}]}),
            exam_year=2025,
            is_original=False,
        )
        session.add(exercise)
        await session.flush()
        for q_no in range(46, 56):
            session.add(ReadingQuestion(
                exercise_id=exercise.id,
                q_no=q_no,
                passage_index=1 if q_no <= 50 else 2,
                stem=f"What is the answer to question {q_no}?",
                options_json=json.dumps({"A": "One", "B": "Two", "C": "Three", "D": "Four"}),
                answer="B",
                explanation_zh="答案由文章主旨得出。",
                evidence="The service is exclusively for registered members." if q_no <= 50 else "The library is exclusively for registered students.",
                ability_tags_json='["main_idea"]',
            ))
        await session.commit()

    app = FastAPI()
    app.include_router(router, prefix="/api")

    async def db():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = db
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
    await engine.dispose()


@pytest.mark.asyncio
async def test_catalog_exposes_structure_and_available_years(reading_api):
    response = await reading_api.get("/api/reading/catalog?level=cet4")
    assert response.status_code == 200
    payload = response.json()
    assert payload["years"] == [2025]
    assert [item["id"] for item in payload["types"]] == [
        "banked_cloze",
        "paragraph_matching",
        "careful_reading",
    ]
    assert (payload["total_questions"], payload["time_limit_minutes"], payload["score_percent"]) == (30, 40, 35)


@pytest.mark.asyncio
async def test_public_exercise_never_reveals_answers_or_explanations(reading_api):
    items = (await reading_api.get("/api/reading/exercises?source=exam&level=cet4&year=2025")).json()
    assert len(items) == 1
    payload = (await reading_api.get(f"/api/reading/exercises/{items[0]['id']}")).json()
    question = payload["questions"][0]
    assert question["options"]["B"] == "Two"
    assert "answer" not in question
    assert "explanation_zh" not in question


@pytest.mark.asyncio
async def test_careful_reading_reveals_each_five_question_passage_separately(reading_api):
    items = (await reading_api.get(
        "/api/reading/exercises?source=exam&level=cet4&year=2025"
    )).json()
    exercise_id = items[0]["id"]
    incomplete = await reading_api.post("/api/reading/attempts", json={
        "id": "careful-p1-incomplete", "exercise_id": exercise_id,
        "passage_index": 1, "duration_ms": 1000,
        "answers": {str(q_no): "B" for q_no in range(46, 50)},
    })
    assert incomplete.status_code == 422
    assert incomplete.json()["detail"] == "请完成本篇全部5题后提交"

    first = await reading_api.post("/api/reading/attempts", json={
        "id": "careful-p1-complete", "exercise_id": exercise_id,
        "passage_index": 1, "duration_ms": 2000,
        "answers": {str(q_no): "B" for q_no in range(46, 51)},
    })
    assert first.status_code == 200
    assert first.json()["passage_index"] == 1
    assert [row["q_no"] for row in first.json()["questions"]] == list(range(46, 51))
    assert first.json()["total"] == 5

    second = await reading_api.post("/api/reading/attempts", json={
        "id": "careful-p2-complete", "exercise_id": exercise_id,
        "passage_index": 2, "duration_ms": 2100,
        "answers": {str(q_no): "B" for q_no in range(51, 56)},
    })
    assert second.status_code == 200
    assert second.json()["passage_index"] == 2
    assert [row["q_no"] for row in second.json()["questions"]] == list(range(51, 56))


def _banked_payload(words: int) -> dict:
    markers = " ".join(f"[{number}]" for number in range(26, 36))
    return {
        "exercise_type": "banked_cloze",
        "title": "Healthy Daily Choices",
        "passages": [
            {
                "label": "Passage",
                "title": "",
                "text": f"{' '.join(['word'] * words)} {markers}",
            }
        ],
        "word_bank": [
            "active", "balance", "careful", "daily", "energy",
            "fitness", "growth", "healthy", "improve", "joyful",
            "kindly", "lively", "mental", "natural", "outdoor",
        ],
        "questions": [
            {
                "q_no": number,
                "passage_index": 1,
                "stem": f"Blank {number}",
                "options": None,
                "answer": letter,
                "explanation_zh": "根据上下文和词性选择该词。",
                "evidence": "word",
                "ability_tags": ["context_logic"],
            }
            for number, letter in zip(range(26, 36), "ABCDEFGHIJ")
        ],
    }


def test_generated_reading_enforces_level_word_count_ranges():
    valid = GeneratedReadingExercise.model_validate(
        _banked_payload(200), context={"level": "cet4"}
    )
    assert valid.exercise_type == "banked_cloze"

    with pytest.raises(ValidationError, match="requires 200-250 words"):
        GeneratedReadingExercise.model_validate(
            _banked_payload(199), context={"level": "cet4"}
        )
    with pytest.raises(ValidationError, match="requires 250-300 words"):
        GeneratedReadingExercise.model_validate(
            _banked_payload(200), context={"level": "cet6"}
        )


def test_word_count_ranges_cover_matching_and_each_careful_passage():
    assert validate_passage_word_counts(
        "cet4", "paragraph_matching", ["word " * 450, "word " * 450]
    ) == [450, 450]
    with pytest.raises(ValueError, match="got 899"):
        validate_passage_word_counts(
            "cet4", "paragraph_matching", ["word " * 899]
        )

    assert validate_passage_word_counts(
        "cet6", "careful_reading", ["word " * 400, "word " * 460]
    ) == [400, 460]
    with pytest.raises(ValueError, match="passage 2 has 461"):
        validate_passage_word_counts(
            "cet6", "careful_reading", ["word " * 400, "word " * 461]
        )


def test_matching_prompt_and_local_repair_keep_passage_index_at_one():
    prompt = build_generation_prompt("cet4", "paragraph_matching", "campus life")
    assert "every question must use passage_index 1" in prompt

    payload = {
        "exercise_type": "paragraph_matching",
        "questions": [
            {"q_no": 36, "passage_index": 3, "answer": "C"},
            {"q_no": 37, "passage_index": 15, "answer": "O"},
        ],
    }
    repaired = normalize_generation_payload(payload, "paragraph_matching")
    assert [question["passage_index"] for question in repaired["questions"]] == [1, 1]


def test_generated_careful_reading_is_one_independent_passage_with_five_questions():
    payload = {
        "exercise_type": "careful_reading",
        "title": "Independent Practice",
        "passages": [{
            "label": "Passage One", "title": "",
            "text": " ".join(["word"] * 300),
        }],
        "word_bank": [],
        "questions": [{
            "q_no": q_no, "passage_index": 1, "stem": f"Question {q_no}?",
            "options": {"A": "One", "B": "Two", "C": "Three", "D": "Four"},
            "answer": "A", "explanation_zh": "根据原文证据可知答案。",
            "evidence": "word", "ability_tags": ["detail"],
        } for q_no in range(46, 51)],
    }
    result = GeneratedReadingExercise.model_validate(payload, context={"level": "cet4"})
    assert len(result.passages) == 1
    assert len(result.questions) == 5

    payload["passages"].append({
        "label": "Passage Two", "title": "", "text": " ".join(["word"] * 300),
    })
    with pytest.raises(ValidationError, match="one passage"):
        GeneratedReadingExercise.model_validate(payload, context={"level": "cet4"})

