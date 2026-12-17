"""Missing exam sections use the real persistence path and an offline authoring fixture."""
import json

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.db.models import Base, ReadingExercise, ReadingQuestion
from backend.reading import service as reading_service
from backend.reading.schemas import GeneratedReadingExercise
from backend.timed_exam import service


def exercise_payload(kind, level, topic):
    """Synthetic test material; never used by the application as a fallback."""
    markers = " ".join(f"[{n}]" for n in range(26, 36))
    if kind == "paragraph_matching":
        passages = [{"label": label, "title": "", "text": topic + " " + "word " * (66 if level == "cet4" else 80)}
                    for label in "ABCDEFGHIJKLMNO"]
        start, count = 36, 10
    else:
        length = (220 if level == "cet4" else 270) if kind == "banked_cloze" else (320 if level == "cet4" else 430)
        passages = [{"label": "Passage One", "title": topic,
                     "text": topic + " " + "word " * length + (markers if kind == "banked_cloze" else "")}]
        start, count = (26, 10) if kind == "banked_cloze" else (46, 5)
    questions = [{
        "q_no": start + index, "passage_index": 1, "stem": f"Question {index + 1}?",
        "options": {"A": "First", "B": "Second", "C": "Third", "D": "Fourth"} if kind == "careful_reading" else None,
        "answer": "B" if kind == "careful_reading" else chr(65 + index),
        "explanation_zh": "根据原文内容选择答案。", "ability_tags": ["detail"],
        "evidence": "word word " + markers if kind == "banked_cloze" else passages[0]["text"][:80],
    } for index in range(count)]
    return GeneratedReadingExercise.model_validate({
        "exercise_type": kind, "title": topic, "passages": passages, "questions": questions,
        "word_bank": ["active", "balance", "careful", "daily", "energy", "fitness", "growth",
                      "healthy", "improve", "joyful", "kindly", "lively", "mental", "natural", "outdoor"]
                     if kind == "banked_cloze" else [],
    }, context={"level": level})


async def seed(db, kind, level="cet4", topic="Existing section", *, hidden=False, question_count=None, source="exam"):
    payload = exercise_payload(kind, level, topic)
    row = ReadingExercise(source=source, level=level, exercise_type=kind, title=topic,
        instruction="Read and answer.", pool_hidden=hidden, content_json=json.dumps({
            "passages": [p.model_dump() for p in payload.passages], "word_bank": payload.word_bank}))
    db.add(row)
    await db.flush()
    for question in payload.questions[:question_count]:
        values = question.model_dump(exclude={"options", "ability_tags"})
        db.add(ReadingQuestion(exercise_id=row.id, **values,
            options_json=json.dumps(question.options) if question.options else None,
            ability_tags_json=json.dumps(question.ability_tags)))
    await db.commit()
    return row.id


@pytest.fixture
async def setup(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    calls, authored = [], []
    state = {"topics": [], "error": None, "fail_at": None}
    actual_create = reading_service.create_generated_exercise

    async def create(session, request, *, pool_hidden=False):
        calls.append({**request.model_dump(), "pool_hidden": pool_hidden})
        return await actual_create(session, request, pool_hidden=pool_hidden)

    async def author(**kwargs):
        authored.append(kwargs)
        if state["error"] and (state["fail_at"] is None or len(authored) == state["fail_at"]):
            raise state["error"]
        topic = state["topics"].pop(0) if state["topics"] else f"Generated subject {len(authored)}"
        return exercise_payload(kwargs["exercise_type"], kwargs["level"], topic), "offline-fixture"

    monkeypatch.setattr(service, "create_generated_exercise", create)
    monkeypatch.setattr(reading_service, "generate_reading_exercise", author)
    async with async_sessionmaker(engine, expire_on_commit=False)() as db:
        yield db, calls, authored, state
    await engine.dispose()


def assert_paper(sections):
    assert [s["type"] for s in sections] == ["banked_cloze", "paragraph_matching", "careful_reading"]
    assert [q["q_no"] for s in sections for q in s["questions"]] == list(range(26, 56))
    careful = sections[2]
    assert len(careful["content"]["passages"]) == 2
    assert [q["passage_index"] for q in careful["questions"]] == [1] * 5 + [2] * 5
    assert {q["answer"] for q in careful["questions"]} == {"B"}
    assert len({q["id"] for s in sections for q in s["questions"]}) == 30


@pytest.mark.asyncio
@pytest.mark.parametrize("level,missing", [("cet4", "paragraph_matching"), ("cet6", "banked_cloze")])
async def test_missing_type_is_generated_without_replacing_existing_sections(setup, level, missing):
    db, calls, authored, _ = setup
    other = "banked_cloze" if missing == "paragraph_matching" else "paragraph_matching"
    existing = await seed(db, other, level)
    await seed(db, "careful_reading", level, "Urban wildlife")
    await seed(db, "careful_reading", level, "History of music")
    sections = await service._build_reading_paper(db, level)
    assert_paper(sections)
    assert next(s for s in sections if s["type"] == other)["source_id"] == existing
    assert [c["exercise_type"] for c in calls] == [missing]
    assert calls[0]["pool_hidden"] is True and calls[0]["use_memory"] is False
    assert "learning_context" not in authored[0]
    generated = next(s for s in sections if s["type"] == missing)
    generated_row = await db.get(ReadingExercise, generated["source_id"])
    assert generated_row.pool_hidden is True and generated_row.source == "mock"


@pytest.mark.asyncio
@pytest.mark.parametrize("level", ["cet4", "cet6"])
async def test_empty_library_builds_all_sections_and_two_careful_topics(setup, level):
    db, calls, authored, _ = setup
    sections = await service._build_reading_paper(db, level)
    assert_paper(sections)
    assert [c["exercise_type"] for c in calls] == ["banked_cloze", "paragraph_matching", "careful_reading", "careful_reading"]
    assert all(c["pool_hidden"] and not c["use_memory"] for c in calls)
    assert all("learning_context" not in entry for entry in authored)
    assert calls[2]["topic_hint"] != calls[3]["topic_hint"]
    assert "generated subject 3" in calls[3]["topic_hint"]
    assert all(row.pool_hidden and row.source == "mock"
               for row in (await db.scalars(select(ReadingExercise))).all())


@pytest.mark.asyncio
async def test_complete_valid_library_wins_over_incomplete_candidates_without_generation(setup):
    db, calls, _, _ = setup
    await seed(db, "banked_cloze", question_count=9, source="ai")
    good = await seed(db, "banked_cloze")
    await seed(db, "banked_cloze", source="mock", hidden=True)
    await seed(db, "paragraph_matching")
    await seed(db, "careful_reading", topic="Incomplete article", question_count=4, source="ai")
    await seed(db, "careful_reading", topic="Ocean conservation")
    await seed(db, "careful_reading", topic="Ancient art")
    sections = await service._build_reading_paper(db, "cet4")
    assert_paper(sections)
    assert sections[0]["source_id"] == good
    assert calls == []


@pytest.mark.asyncio
async def test_duplicate_article_is_rejected_then_only_missing_careful_passage_is_added(setup):
    db, calls, _, state = setup
    await seed(db, "banked_cloze")
    await seed(db, "paragraph_matching")
    first = await seed(db, "careful_reading", topic="Urban wildlife")
    await seed(db, "careful_reading", topic="Urban wildlife")
    await seed(db, "careful_reading", topic="Hidden candidate", hidden=True)
    state["topics"] = ["Urban wildlife", "History of libraries"]
    sections = await service._build_reading_paper(db, "cet4")
    assert_paper(sections)
    assert len(calls) == 2 and all(c["exercise_type"] == "careful_reading" for c in calls)
    assert all("urban wildlife" in c["topic_hint"] for c in calls)
    passages = sections[2]["content"]["passages"]
    assert [p["title"] for p in passages] == ["Urban wildlife", "History of libraries"]
    assert (await db.get(ReadingExercise, first)).pool_hidden is False


@pytest.mark.asyncio
async def test_repeated_duplicate_generation_stops_without_a_partial_paper(setup):
    db, calls, _, state = setup
    await seed(db, "banked_cloze")
    await seed(db, "paragraph_matching")
    await seed(db, "careful_reading", topic="Urban wildlife")
    state["topics"] = ["Urban wildlife"] * 4
    with pytest.raises(ValueError, match="补题后仍缺少"):
        await service._build_reading_paper(db, "cet4")
    assert len(calls) == 4


@pytest.mark.asyncio
@pytest.mark.parametrize("prefix", ["题目生成三次仍未通过结构校验：", "阅读正文长度修复未通过校验："])
async def test_careful_validation_failure_advances_topic_without_logging_content(setup, caplog, prefix):
    db, calls, _, state = setup
    await seed(db, "banked_cloze")
    await seed(db, "paragraph_matching")
    await seed(db, "careful_reading", topic="Existing article")
    reason = "cet4 careful reading requires 300-350 words per passage; passage 1 has 281"
    state.update(error=ValueError(prefix + reason + " [input_value='PRIVATE_PASSAGE']"), fail_at=1)

    paper = await service._build_reading_paper(db, "cet4")

    assert_paper(paper)
    assert len(calls) == 2
    assert "New topic: urban wildlife conservation." in calls[0]["topic_hint"]
    assert "New topic: history of scientific discoveries." in calls[1]["topic_hint"]
    assert reason in caplog.text and "PRIVATE_PASSAGE" not in caplog.text
    generated = await db.get(ReadingExercise, paper[2]["content"]["passages"][1]["source_id"])
    assert generated.source == "mock" and generated.pool_hidden
    assert_paper(await service._build_reading_paper(db, "cet4"))
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_careful_validation_failure_exhausts_only_four_topics(setup, caplog):
    db, calls, _, state = setup
    await seed(db, "banked_cloze")
    await seed(db, "paragraph_matching")
    state["error"] = ValueError("题目生成三次仍未通过结构校验：PRIVATE_PASSAGE")
    with pytest.raises(ValueError, match="补题后仍缺少"):
        await service._build_reading_paper(db, "cet4")
    assert len(calls) == 4
    assert len({call["topic_hint"] for call in calls}) == 4
    assert caplog.text.count("reading structure validation failed") == 4
    assert "PRIVATE_PASSAGE" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [401, 429, "network", "configuration"])
async def test_careful_provider_or_configuration_failure_is_not_retried(setup, failure):
    db, calls, _, state = setup
    await seed(db, "banked_cloze")
    await seed(db, "paragraph_matching")
    request = httpx.Request("POST", "https://example.invalid/chat/completions")
    if isinstance(failure, int):
        error = httpx.HTTPStatusError("controlled HTTP failure", request=request,
                                      response=httpx.Response(failure, request=request))
    elif failure == "network":
        error = httpx.ReadTimeout("controlled timeout", request=request)
    else:
        error = ValueError("未配置阅读题生成模型的 OPENAI_API_KEY")
    state["error"] = error
    with pytest.raises(type(error)) as caught:
        await service._build_reading_paper(db, "cet4")
    assert caught.value is error and len(calls) == 1
    assert (await db.scalars(select(ReadingExercise).where(
        ReadingExercise.exercise_type == "careful_reading"))).all() == []


@pytest.mark.asyncio
async def test_provider_failure_is_preserved_without_fake_content(setup):
    db, calls, _, state = setup
    state["error"] = RuntimeError("controlled provider failure")
    with pytest.raises(RuntimeError) as caught:
        await service._build_reading_paper(db, "cet4")
    assert caught.value is state["error"] and len(calls) == 1
    assert (await db.scalars(select(ReadingExercise))).all() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("fail_at", [2, 3, 4])
async def test_retry_reuses_committed_partial_successes_across_sessions(setup, fail_at):
    db, calls, authored, state = setup
    # Neither another level's mock material nor the ordinary hidden reading
    # pool may be borrowed to avoid the required generation.
    for kind in ("banked_cloze", "paragraph_matching", "careful_reading"):
        await seed(db, kind, source="ai", hidden=True, topic="Ordinary pool candidate")
        await seed(db, kind, level="cet6", source="mock", hidden=True, topic="Other level mock")
    state.update(error=RuntimeError("controlled later-section failure"), fail_at=fail_at)
    with pytest.raises(RuntimeError, match="later-section failure"):
        await service._build_reading_paper(db, "cet4")
    await db.rollback()
    saved = (await db.scalars(select(ReadingExercise).where(
        ReadingExercise.level == "cet4", ReadingExercise.source == "mock"))).all()
    saved_ids = {row.id for row in saved}
    assert len(saved_ids) == fail_at - 1 and all(row.pool_hidden for row in saved)
    await db.rollback()
    state["error"] = None
    async with async_sessionmaker(db.bind, expire_on_commit=False)() as reopened:
        paper = await service._build_reading_paper(reopened, "cet4")
        assert_paper(paper)
        used_ids = {paper[0]["source_id"], paper[1]["source_id"],
                    *(p["source_id"] for p in paper[2]["content"]["passages"])}
        assert saved_ids <= used_ids
        assert len(calls) == len(authored) == 5  # four successes, one failed request
        reused = await service._build_reading_paper(reopened, "cet4")
        assert_paper(reused)
        assert len(calls) == 5
        for used_id in used_ids:
            assert (await reopened.get(ReadingExercise, used_id)).source == "mock"


@pytest.mark.asyncio
async def test_ai_mode_excludes_archived_exam_questions(setup):
    db, calls, _, _ = setup
    for kind in ("banked_cloze", "paragraph_matching", "careful_reading"):
        await seed(db, kind, source="exam")
    paper = await service._build_reading_paper(db, "cet4", generated_only=True)
    assert_paper(paper)
    assert len(calls) == 4


@pytest.mark.asyncio
@pytest.mark.parametrize("level, word_limits", [("cet4", (120, 180)), ("cet6", (150, 200))])
async def test_ai_writing_and_translation_are_authored_for_the_requested_level(
    monkeypatch, level, word_limits
):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, MagicMock

    author = MagicMock()
    client = author.return_value.__aenter__.return_value
    payload = {
        "writing": "Discuss how a university can support student volunteering in the local community.",
        "translation": "这是用于离线测试的中文段落。" * 13,
    }
    client.chat.completions.create = AsyncMock(return_value=SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
    ))
    monkeypatch.setattr(service, "AsyncOpenAI", author)
    monkeypatch.setattr(service, "settings", SimpleNamespace(
        text_model=lambda: SimpleNamespace(protocol="openai", api_key="test", base_url="https://example.org", model="test")
    ))
    result = await service._subjective_prompts(level)
    assert payload["writing"] in result["writing"]["prompt"]
    assert all(str(n) in result["writing"]["prompt"] for n in word_limits)
    assert result["translation"]["prompt"] == payload["translation"]
    assert level.upper() in client.chat.completions.create.call_args.kwargs["messages"][0]["content"]
