"""Generation gates use fake credentials and in-memory data, never a live provider."""

import asyncio
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend import generation_guard as guard
from backend.api import listening as listening_api, reading as reading_api, timed_exam as timed_api
from backend.config import Settings
from backend.db.models import Base, ListeningGenerationPool, ReadingGenerationPool, TimedExamSession
from backend.db.session import get_session
from backend.listening import pool as listening
from backend.reading import pool as reading
from backend.timed_exam import pool as timed, service as timed_service


def provider_error(status):
    response = httpx.Response(status, request=httpx.Request("POST", "https://provider.invalid/v1"))
    return httpx.HTTPStatusError("private provider body must not reach the user", request=response.request, response=response)


@pytest.fixture(autouse=True)
def isolated_generation(monkeypatch):
    settings = Settings(_env_file=None, llm_provider="anthropic", openai_api_key="pool-test-key", tts_api_key="", tts_provider="edge")
    monkeypatch.setattr(guard, "settings", settings)
    monkeypatch.setattr(guard, "_blocked", None)
    monkeypatch.setattr(guard, "_blocked_until", 0)
    monkeypatch.setattr(guard, "_blocked_configuration", "")
    monkeypatch.setattr(timed, "audio_available", lambda: True)
    monkeypatch.setattr(timed, "_auto_requested", set())
    for pool in (listening, reading, timed):
        monkeypatch.setattr(pool, "_queue", asyncio.Queue())
        monkeypatch.setattr(pool, "_queued", set())
        monkeypatch.setattr(pool, "_ensure_worker", lambda: None)
    return settings


@pytest_asyncio.fixture
async def sessions(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    for module in (listening, reading, timed, timed_service):
        monkeypatch.setattr(module, "async_session_factory", factory)
    yield factory
    await engine.dispose()


@pytest_asyncio.fixture
async def client(sessions):
    app = FastAPI()
    for module in (listening_api, reading_api, timed_api):
        app.include_router(module.router, prefix="/api")

    async def database():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = database
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        yield client


def test_gate_uses_primary_route_even_with_default_anthropic_provider(isolated_generation):
    assert isolated_generation.llm_provider == "anthropic"
    assert guard.generation_enabled()
    isolated_generation.openai_api_key = ""
    isolated_generation.anthropic_api_key = "anthropic-only-test-key"
    isolated_generation.judge_openai_api_key = "judge-only-test-key"
    assert not guard.generation_enabled()
    assert "主 API" in guard.generation_problem().detail


@pytest.mark.parametrize("key", ["", "   ", "sk-xxx", "your_api_key", "placeholder"])
def test_missing_and_placeholder_keys_do_not_start_pool_workers(isolated_generation, key):
    isolated_generation.openai_api_key = key
    listening.schedule_refill(level="cet4", section="news", topic_tag="科技")
    reading.schedule_refill(level="cet4", exercise_type="careful_reading", topic_hint="science")
    timed.schedule_refill("cet4")
    assert all(pool._queue.empty() for pool in (listening, reading, timed))


def test_refill_queues_only_requested_combinations_and_startup_is_free():
    reading.warm_all_candidates()
    timed.warm_all_candidates()
    assert reading._queue.empty() and timed._queue.empty()
    for _ in range(2):
        listening.schedule_refill(level="cet4", section="news", topic_tag="科技", warm_all_topics=True)
        reading.schedule_refill(level="cet6", exercise_type="careful_reading", topic_hint=" science ", warm_all_topics=True)
        timed.schedule_refill("cet6")
    assert listening._queue.qsize() == reading._queue.qsize() == timed._queue.qsize() == 1
    assert listening._queue.get_nowait() == listening.PoolKey("cet4", "news", "科技")
    assert reading._queue.get_nowait() == reading.PoolKey("cet6", "careful_reading", "science")
    assert timed._queue.get_nowait() == "cet6"


@pytest.mark.parametrize("status, phrase", [(401, "密钥无效"), (402, "余额不足"), (403, "无访问权限")])
def test_permanent_provider_errors_cool_all_queues_then_allow_explicit_retry(monkeypatch, status, phrase):
    moment = [100.0]
    monkeypatch.setattr(guard.time, "monotonic", lambda: moment[0])
    problem = guard.record_failure(provider_error(status))
    assert phrase in problem.detail
    assert problem.retry_after == 60
    assert not listening.generation_enabled()
    assert not reading.generation_enabled()
    assert not timed.generation_enabled()
    listening.schedule_refill(level="cet4", section="news", topic_tag="教育")
    reading.schedule_refill(level="cet6", exercise_type="careful_reading", topic_hint="health")
    timed.schedule_refill("cet6")
    assert all(pool._queue.empty() for pool in (listening, reading, timed))
    moment[0] += 61
    assert guard.generation_enabled()
    assert all(pool._queue.empty() for pool in (listening, reading, timed))


def test_changing_primary_route_clears_the_old_provider_cooldown(isolated_generation):
    guard.record_failure(provider_error(402))
    isolated_generation.openai_api_key = "replacement-pool-test-key"
    assert guard.generation_enabled()


def test_wrapped_provider_errors_keep_their_status_without_matching_arbitrary_numbers():
    assert guard.provider_status(ValueError("generation failed after 4 attempts: Error code: 402")) == 402
    assert guard.provider_status(ValueError("expected 401 words")) is None
    outer = ValueError("generation failed")
    outer.__cause__ = provider_error(403)
    assert guard.provider_status(outer) == 403


@pytest.mark.asyncio
async def test_billing_failure_stops_later_items_across_all_pools(sessions, monkeypatch):
    build = AsyncMock(side_effect=provider_error(402))
    other = AsyncMock()
    prepare = AsyncMock()
    monkeypatch.setattr(listening, "build_generated_passage", build)
    monkeypatch.setattr(reading, "create_generated_exercise", other)
    monkeypatch.setattr(timed, "prepare_exam", prepare)
    await listening.refill_candidate(listening.PoolKey("cet4", "news", "科技"))
    await listening.refill_candidate(listening.PoolKey("cet4", "news", "教育"))
    await reading.refill_candidate(reading.PoolKey("cet6", "careful_reading", "health"))
    await timed.refill_candidate("cet6")
    build.assert_awaited_once()
    other.assert_not_awaited()
    prepare.assert_not_awaited()
    async with sessions() as session:
        failed = await session.scalar(select(ListeningGenerationPool))
        assert failed.status == "failed" and "余额不足" in failed.last_error
        assert await session.scalar(select(func.count()).select_from(ListeningGenerationPool)) == 1
        assert await session.scalar(select(func.count()).select_from(ReadingGenerationPool)) == 0
        assert await session.scalar(select(func.count()).select_from(TimedExamSession)) == 0


REQUESTS = [
    (listening_api, "build_generated_passage", "/api/listening/generated", {"level": "cet4", "section": "news", "topic_tag": "科技"}),
    (reading_api, "create_generated_exercise", "/api/reading/exercises", {"level": "cet4", "exercise_type": "careful_reading", "topic_hint": "science"}),
]


@pytest.mark.parametrize("module, method, path, body", REQUESTS)
@pytest.mark.parametrize("status, phrase", [(401, "密钥无效"), (402, "余额不足"), (403, "无访问权限")])
@pytest.mark.asyncio
async def test_generation_api_reports_provider_failure_once_then_cools(client, monkeypatch, module, method, path, body, status, phrase):
    build = AsyncMock(side_effect=provider_error(status))
    monkeypatch.setattr(module, method, build)
    for _ in range(2):
        response = await client.post(path, json=body)
        assert response.status_code == (402 if status == 402 else 503)
        assert phrase in response.json()["detail"]
        assert "private provider" not in response.text
        assert "Retry-After" in response.headers
    build.assert_awaited_once()


@pytest.mark.parametrize("path, body", [(row[2], row[3]) for row in REQUESTS] + [("/api/timed-exams", {"level": "cet6"})])
@pytest.mark.asyncio
async def test_missing_main_key_is_a_configuration_error_not_an_empty_placeholder(client, isolated_generation, path, body):
    isolated_generation.openai_api_key = ""
    response = await client.post(path, json=body)
    assert response.status_code == 503
    assert "未配置可用的主 API 密钥" in response.json()["detail"]
    assert "占位" not in response.text
    assert all(pool._queue.empty() for pool in (listening, reading, timed))


@pytest.mark.asyncio
async def test_timed_exam_preserves_425_and_queues_only_the_requested_level(client):
    response = await client.post("/api/timed-exams", json={"level": "cet6"})
    assert response.status_code == 425
    assert "正在准备" in response.json()["detail"]
    assert timed._queue.qsize() == 1
    assert timed._queue.get_nowait() == "cet6"


@pytest.mark.asyncio
async def test_timed_exam_reports_audio_unavailability_before_scheduling(client, monkeypatch):
    monkeypatch.setattr(timed, "audio_available", lambda: False)
    response = await client.post("/api/timed-exams", json={"level": "cet4"})
    assert response.status_code == 503
    assert "语音服务" in response.json()["detail"]
    assert timed._queue.empty()


async def finish_timed_queue():
    """Run the real serial worker against the test's mocked preparation boundary."""
    worker = asyncio.create_task(timed._worker_loop())
    try:
        await asyncio.wait_for(timed._queue.join(), timeout=5)
    finally:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker


@pytest.mark.asyncio
@pytest.mark.parametrize("query, expected", [
    ("", {"cet4", "cet6"}), ("?level=cet4", {"cet4"}), ("?level=cet6", {"cet6"}),
])
async def test_status_access_prepares_only_requested_levels_once(client, query, expected):
    assert timed._queue.empty()
    for _ in range(6):
        response = await client.get("/api/timed-exams/pool/status" + query)
        assert response.status_code == 200
        levels = response.json()["levels"]
        assert set(levels) == {"cet4", "cet6"}  # Keep the old response shape.
        assert {level for level, state in levels.items() if state["status"] == "building"} == expected
        assert all(not state["has_candidate"] for state in levels.values())
    assert timed._queue.qsize() == len(expected)
    assert timed._queued == timed._auto_requested == expected


@pytest.mark.asyncio
async def test_status_rejects_invalid_level_without_starting_work(client):
    response = await client.get("/api/timed-exams/pool/status?level=cet5")
    assert response.status_code == 422
    assert timed._queue.empty()


@pytest.mark.asyncio
@pytest.mark.parametrize("blocked_by", ["key", "audio", "billing"])
async def test_status_respects_service_gate_without_consuming_automatic_attempt(client, isolated_generation, monkeypatch, blocked_by):
    if blocked_by == "key":
        isolated_generation.openai_api_key = ""
    elif blocked_by == "audio":
        monkeypatch.setattr(timed, "audio_available", lambda: False)
    else:
        guard.record_failure(provider_error(402))
    response = await client.get("/api/timed-exams/pool/status")
    assert response.status_code == 200
    assert response.json()["generation_enabled"] is False
    assert timed._queue.empty() and not timed._auto_requested


@pytest.mark.asyncio
async def test_legacy_polling_alone_reaches_ready_without_a_post(client, sessions, monkeypatch):
    async def prepare(exam_id, *, ready_status):
        async with sessions() as session:
            exam = await session.get(TimedExamSession, exam_id)
            exam.status = ready_status
            exam.content_json = '{"private_answer": "B"}'
            await session.commit()

    build = AsyncMock(side_effect=prepare)
    monkeypatch.setattr(timed, "prepare_exam", build)
    await client.get("/api/timed-exams/pool/status")
    await finish_timed_queue()
    for _ in range(3):
        response = await client.get("/api/timed-exams/pool/status")
        assert all(state["status"] == "ready" and state["has_candidate"] for state in response.json()["levels"].values())
        assert "private_answer" not in response.text
    assert build.await_count == 2 and timed._queue.empty()
    async with sessions() as session:
        assert await session.scalar(select(func.count()).select_from(TimedExamSession)) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("raises", [True, False])
async def test_old_failure_gets_one_automatic_attempt_then_only_post_can_retry(client, sessions, monkeypatch, raises):
    async with sessions() as session:
        session.add(TimedExamSession(id="previous-deployment", user_id=1, level="cet6", status="pool_failed", error_message="previous failure"))
        await session.commit()

    async def fail(exam_id, *, ready_status):
        if raises:
            raise RuntimeError("private preparation error")
        async with sessions() as session:
            exam = await session.get(TimedExamSession, exam_id)
            exam.status = "failed"
            exam.error_message = "private preparation error"
            await session.commit()

    build = AsyncMock(side_effect=fail)
    monkeypatch.setattr(timed, "prepare_exam", build)
    await client.get("/api/timed-exams/pool/status?level=cet6")
    await finish_timed_queue()
    build.assert_awaited_once()
    # Even well beyond a cooldown, periodic GET must not start another attempt.
    async with sessions() as session:
        rows = (await session.scalars(select(TimedExamSession))).all()
        for row in rows:
            row.updated_at = datetime.now(UTC) - timedelta(days=2 if row.id == "previous-deployment" else 1)
        await session.commit()
    for _ in range(6):
        response = await client.get("/api/timed-exams/pool/status?level=cet6")
        state = response.json()["levels"]["cet6"]
        assert state["status"] == "empty" and not state["has_candidate"]
        assert state["last_error"] == "题目生成暂时失败，请稍后重试。"
        assert "private preparation error" not in response.text
        assert timed._queue.empty()
    response = await client.post("/api/timed-exams", json={"level": "cet6"})
    assert response.status_code == 425 and timed._queue.qsize() == 1
    await finish_timed_queue()
    await client.get("/api/timed-exams/pool/status?level=cet6")
    assert build.await_count == 2 and timed._queue.empty()


@pytest.mark.parametrize("status, phrase", [(401, "密钥无效"), (402, "余额不足"), (403, "无访问权限")])
@pytest.mark.asyncio
async def test_prepare_exam_keeps_provider_error_and_blocks_other_queues(sessions, monkeypatch, status, phrase):
    async with sessions() as session:
        session.add(TimedExamSession(id="test-failure", user_id=1, level="cet4", status="pool_building", phase="ready"))
        await session.commit()
    build = AsyncMock(side_effect=provider_error(status))
    monkeypatch.setattr(timed_service, "_build_reading_paper", build)
    await timed_service.prepare_exam("test-failure", ready_status="pool_ready")
    async with sessions() as session:
        exam = await session.get(TimedExamSession, "test-failure")
        assert exam.status == "failed"
        assert phrase in exam.error_message
        assert "private provider" not in exam.error_message
    build.assert_awaited_once()
    assert not guard.generation_enabled()


@pytest.mark.asyncio
@pytest.mark.parametrize("level, section", [("cet4", "recording"), ("cet6", "news")])
async def test_reject_wrong_listening_section_before_claim(client, monkeypatch, level, section):
    claim = AsyncMock(return_value=None)
    monkeypatch.setattr(listening_api, "claim_candidate", claim)
    monkeypatch.setattr(listening_api, "build_generated_passage", AsyncMock(side_effect=provider_error(401)))
    response = await client.post("/api/listening/generated", json={"level": level, "section": section})
    assert response.status_code == 422
    claim.assert_not_awaited()


@pytest.mark.asyncio
async def test_listening_retries_instead_of_relabeling_news_as_cet6_recording(monkeypatch):
    import json

    from backend.listening import generate

    def response(section, text):
        question = {"stem": "Why?", "options": dict(zip("ABCD", "1234", strict=True)), "answer": "A"}
        return json.dumps({"section": section, "transcript": text, "questions": [question]})

    call = AsyncMock(side_effect=[response("news", "News."), response("recording", "A lecture.")])
    monkeypatch.setattr(generate, "AsyncOpenAI", lambda **kwargs: object())
    monkeypatch.setattr(generate, "_call_llm", call)
    result = await generate.generate_passage(level="cet6", section="recording")
    assert result["transcript"] == "A lecture."
    assert call.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("level, valid, stale", [("cet4", "news", "recording"), ("cet6", "recording", "news")])
async def test_generated_history_filters_legacy_mismatches_before_limit(client, sessions, level, valid, stale):
    from datetime import UTC, datetime, timedelta

    from backend.db.models import GeneratedListeningPassage

    async with sessions() as db:
        now = datetime.now(UTC)
        for index, section in enumerate((valid, stale)):
            db.add(GeneratedListeningPassage(
                level=level, section=section, index_in_section=index + 1,
                transcript="Archived sample", model_name="test", created_at=now + timedelta(minutes=index),
            ))
        await db.commit()

    url = "/api/listening/generated"
    result = (await client.get(url, params={"level": level, "limit": 1})).json()
    assert [p["section"] for p in result] == [valid]
    assert len((await client.get(url)).json()) == 2
