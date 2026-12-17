"""Contract and lifecycle tests for the local study centre. No user DB or live provider."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import chat, personal, profile, translation, vocab_data
from backend.db.models import (
    Base,
    Book,
    LearningEvent,
    ListeningPassage,
    ReadingAttempt,
    ReviewEvent,
    Word,
)
from backend.db.session import get_session
from backend.progress import trail
from backend.progress.insights import practice_summary
from backend.vocab.ebbinghaus import study_date

pytestmark = pytest.mark.asyncio
base = "/api/progress/"
settings = "/api/profile/settings"
feedback = base + "recommendations/feedback"


@pytest.fixture
async def env(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def session():
        async with factory() as db:
            yield db

    app = FastAPI()
    for mod in (personal, profile, vocab_data, chat, translation):
        app.include_router(mod.router, prefix="/api")
    monkeypatch.setattr(trail, "_assessments", lambda *a: [])
    monkeypatch.setattr(trail, "_pronunciation", lambda *a: [])
    monkeypatch.setattr(personal.assessment, "verified_easy", lambda *a: set())
    app.dependency_overrides[get_session] = session
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c, factory
    await engine.dispose()


async def post(c, action, key, mod="coach", **data):
    return await c.post(
        base + "events",
        json={"level": "cet4", "event_id": key, "module": mod, "action": action, "data": data},
    )


async def overview(c, **params):
    r = await c.get(base + "overview", params=params)
    r.raise_for_status()
    return r.json()


async def configure(c, **changes):
    data = (await c.get(settings)).json()
    r = await c.put(settings, json={**data["settings"], **changes, "version": data["version"]})
    r.raise_for_status()


async def test_translation_grade_evidence_and_personal_recommendation(env, monkeypatch):
    c, factory = env

    async def fake(prompt, data, schema, check, tokens):
        assert "event_id" not in data
        return translation.Feedback(
            meaning=4,
            vocabulary=2,
            grammar=2,
            flow=2,
            changes=[
                dict(kind="漏译", quote="", reason="细节", suggestion="Include details."),
                dict(kind="优化", quote="Test", reason="可选", suggestion="Improve it."),
            ],
            summary="反馈正文",
            improved="改译正文",
        )

    monkeypatch.setattr(translation, "_generate", fake)

    async def grade(key, material, zh, assisted=False, action="complete", mode="passage", **extra):
        resp = await post(
            c,
            action,
            key,
            "translation",
            mode=mode,
            material_id=material,
            source="library",
            assisted=assisted,
            index=0,
            **extra,
        )
        resp.raise_for_status()
        request = dict(
            level="cet4",
            event_id=key,
            mode=mode,
            zh=zh,
            reference="private reference",
            answer="Test original",
        )
        response = await c.post("/api/translation/review", json=request)
        response.raise_for_status()
        return response.json()["recorded"]

    assert await grade("orig", "first", "第一篇")
    assert await grade("orig", "first", "第一篇")
    assert await grade("redo", "first", "第一篇", True, "review")
    assert await grade("other-id", "second", "第一篇。")
    assert await grade("helped", "third", "辅助篇", True)
    assert await grade("timed", "fourth", "限时篇", duration_ms=120000)
    assert await grade("word", "fifth", "单词", mode="term")
    await post(c, "complete", "dialog", "translation", mode="dialogue")
    await post(
        c,
        "complete",
        "ungraded",
        "translation",
        mode="sentence",
        material_id="plain",
        assisted=False,
    )
    view = await overview(c, minutes=15)

    def metric(view):
        return next(m for m in view["metrics"] if m["id"] == "translation")

    item = metric(view)
    assert item["total"] == 3 and item["rate"] is None
    info = item["translation"]
    assert info["submitted"] == 7 and info["independent"] == 4
    assert sorted(g["mean"] for g in info["groups"]) == [10, 10]
    assert info["issues"] == [dict(label="漏译", count=3, topics=3)]
    assert metric((await c.get("/api/profile?days=30")).json()) == item
    proof = (await c.get(base + "evidence?level=cet4&metric=translation")).json()
    assert proof["total"] == 7 and proof["metric"] == item
    assert metric(await overview(c, level="cet6"))["total"] == 0
    tasks = [view["recommendation"], *view["alternatives"]]
    assert any(t and t["path"] == "/translation?train=sentence" for t in tasks)
    assert not (
        await post(
            c,
            "complete",
            "fake-grade",
            "translation",
            mode="passage",
            grade={"scores": {"meaning": 6}},
        )
    ).is_success
    async with factory() as session:
        raw = " ".join((await session.scalars(select(LearningEvent.data_json))).all())
        assert not any(
            s in raw
            for s in ("Test original", "private reference", "第一篇", "改译正文", "反馈正文")
        )
    await configure(c, tracking=False, personalized=False)
    assert not await grade("off", "private", "未记录")
    stopped = await overview(c, minutes=15)
    assert all(
        not t or "?train=" not in t["path"]
        for t in [stopped["recommendation"], *stopped["alternatives"]]
    )
    assert metric(stopped) == item
    await c.delete(base + "trail?level=cet4")
    assert metric(await overview(c))["total"] == 0


async def test_steps_are_idempotent_scoped_and_optional(env):
    c, _ = env
    assert (await post(c, "mark", "a", "wordbook", material_id=2)).json()["stored"]
    assert (await post(c, "mark", "a", "wordbook", material_id=2)).json()["duplicate"]
    assert (await post(c, "step", "a")).status_code == 409
    assert (await post(c, "launch", "fake")).status_code == 422
    assert (await post(c, "complete", "raw", answer="test")).status_code == 422
    assert (await post(c, "complete", "forged", "reading", correct=True)).is_success
    view = await overview(c)
    assert not any(m["rate"] for m in view["metrics"])
    assert len(view["recent"]) == 2
    assert not (await overview(c, level="cet6"))["recent"]
    cookies = dict(c.cookies)
    c.cookies.clear()
    assert not (await overview(c))["recent"]
    c.cookies.update(cookies)
    await configure(c, tracking=False)
    assert (await post(c, "step", "disabled")).json()["disabled"]
    assert (await c.delete(base + "trail?level=cet4")).is_success
    assert not (await overview(c))["recent"]


async def test_time_device_filters_opening_and_stop_do_not_complete(env):
    c, _ = env
    view = await overview(c, minutes=5, audio=False, mic=False)
    task = view["recommendation"]
    assert task["module"] == "coach"
    assert all(
        t["minutes"] <= 5 and t["module"] not in ("speaking", "listening", "pronunciation")
        for t in [task, *view["alternatives"]]
    )
    request = {"id": task["id"], "action": "start", "level": "cet4"}
    r = (await c.post(feedback, json=request)).json()
    assert r["path"].startswith("/coach?case=0")
    params = {"id": r["run_id"], "level": "cet4"}
    assert (await c.get(base + "active", params=params)).json()["status"] == "active"
    await post(c, "view", "a", material_id=0)
    await post(c, "complete", "b", material_id=1)
    assert not (await overview(c))["followups"]
    await c.post(feedback, json=dict(**params, action="stop"))
    await post(c, "complete", "c", material_id=0)
    assert not (await overview(c))["followups"]
    assert (await c.get(base + "active", params=params)).json()["status"] == "expired"
    assert (await c.post(feedback, json=dict(request, action="skip"))).is_success
    assert (await c.post(feedback, json=request)).status_code == 409
    assert (await overview(c, minutes=5, audio=False))["recommendation"]["module"] != "coach"


def reading(key, mid, assistance="none", at=None):
    result = {
        "level": "cet4",
        "source": "ai",
        "exercise_type": "careful_reading",
        "assistance": assistance,
        "questions": [
            {"q_no": 46, "is_correct": True, "answer": "NEVER_EXPORT", "ability_tags": ["detail"]}
        ],
    }
    return ReadingAttempt(
        id=key,
        user_id=1,
        exercise_id=mid,
        payload_json="{}",
        result_json=json.dumps(result),
        created_at=at or datetime.now(UTC),
    )


async def test_cross_day_checks_only_use_new_independent_sources_and_retract(env):
    c, factory = env
    task = (await overview(c, minutes=5, audio=False))["recommendation"]
    result = (
        await c.post(feedback, json={"level": "cet4", "id": task["id"], "action": "start"})
    ).json()
    await post(c, "complete", "exercise", material_id=0, assisted=True)
    params = {"level": "cet4", "id": result["run_id"]}
    assert (await c.get(base + "active", params=params)).json()["status"] == "completed"
    assert (await overview(c))["followups"][0]["status"] == "waiting"
    async with factory() as db:
        day = datetime.now(UTC) - timedelta(days=1)
        await db.execute(
            update(LearningEvent).where(LearningEvent.action == "launch").values(created_at=day)
        )
        await db.execute(
            update(LearningEvent)
            .where(LearningEvent.action == "complete")
            .values(created_at=day + timedelta(milliseconds=1))
        )
        db.add_all(
            [
                reading("old", 1, "hint", day - timedelta(days=40)),
                reading("repeat", 1),
                reading("unknown", 2, "unknown"),
            ]
        )
        await db.commit()
    view = await overview(c)
    assert view["followups"][0]["status"] == "due"
    assert not any(m["rate"] for m in view["metrics"])
    async with factory() as db:
        db.add(reading("ok", 3))
        await db.commit()
    view = await overview(c)
    assert view["followups"][0]["status"] == "verified"
    assert "NEVER_EXPORT" not in json.dumps(view)
    metric = next(m for m in view["metrics"] if m["id"].endswith(":all"))
    assert metric["total"] == 1 and metric["status"] == "limited"
    evidence = (
        await c.get(base + "evidence", params={"level": "cet4", "metric": metric["id"]})
    ).json()
    assert len(evidence["items"]) == 3
    assert (await c.get(base + "timeline?level=cet4&kind=retest")).json()["total"] == 1
    async with factory() as db:
        await db.execute(delete(ReadingAttempt).where(ReadingAttempt.id == "ok"))
        await db.commit()
    assert (await overview(c))["followups"][0]["status"] == "due"


async def test_memory_opt_in_only_and_provider_failure(env, monkeypatch):
    c, _ = env
    calls = []

    class Fake:
        async def stream(self, messages, system):
            calls.append((messages, system))
            yield "检查原文依据。"

    monkeypatch.setattr(personal, "get_llm_client", Fake)
    monkeypatch.setattr(chat, "get_llm_client", Fake)
    monkeypatch.setattr(chat.assessment, "memory_summary", lambda *args: {})
    await post(
        c,
        "step",
        "miss",
        "dictation",
        material_id=35,
        correct=False,
        assisted=False,
        skill="spelling",
        step="recall",
    )
    plan = base + "plan?level=cet4&minutes=5&audio=false"
    assert not (await c.post(plan)).json()["used_ai"] and not calls
    await configure(c, interests="NEVER_EXPORT", ai_memory=True)
    assert (await c.post(plan)).json()["used_ai"]
    assert "无提示拼写" in str(calls) and "NEVER_EXPORT" not in str(calls)
    request = {
        "mode": "study_plan",
        "level": "CET-4",
        "messages": [{"role": "user", "content": "复习"}],
        "skill_id": None,
    }
    await c.post("/api/chat", json=request)
    assert "learning_profile" in calls[-1][1] and "NEVER_EXPORT" not in calls[-1][1]
    memory = (await overview(c))["memories"][0]
    await c.post(base + "memories/dismiss", json={"level": "cet4", "id": memory["id"]})
    assert not (await overview(c))["memories"]
    monkeypatch.setattr(personal, "get_llm_client", lambda: None)
    assert not (await c.post(plan)).json()["used_ai"]
    await configure(c, personalized=False)
    await c.post("/api/chat", json=request)
    assert "learning_profile" not in calls[-1][1]


async def test_word_feedback_retries_and_recall_evidence(env):
    c, factory = env
    async with factory() as db:
        db.add(Book(id=1, code="cet4", name_zh="四级"))
        db.add(
            Word(id=1, book_id=1, list_no=1, index_in_list=1, en="test", zh="测试", zh_full="测试")
        )
        await db.commit()
    headers = {"X-CET-Submission": "unique-01"}
    url = "/api/vocab/review"
    payload = {"word_id": 1, "remembered": True}
    for _ in range(2):
        assert (await c.post(url, json=payload, headers=headers)).json()["total_num"] == 1
    assert (
        await c.post(url, json=dict(payload, remembered=False), headers=headers)
    ).status_code == 409
    async with factory() as db:
        assert await db.scalar(select(func.count()).select_from(ReviewEvent)) == 1
    for i in range(3):
        await post(
            c,
            "step",
            str(i),
            "dictation",
            material_id=1,
            skill="spelling",
            step="recall",
            assisted=i == 0,
            correct=i != 1,
        )
    view = await overview(c)
    metric = next(m for m in view["metrics"] if m["id"] == "spelling")
    assert metric["total"] == 1 and metric["correct"] == 0
    assert view["summary"]["practice_count"] == 1
    assert view["recommendation"]["path"].startswith("/dictation?")


async def test_resumed_listening_is_not_blind_listening(env, tmp_path):
    c, factory = env
    audio = tmp_path / "sample.mp3"
    async with factory() as db:
        db.add(
            ListeningPassage(
                id=5,
                level="cet4",
                exam_year=2021,
                exam_month=12,
                set_no=1,
                section="news",
                index_in_section=1,
                transcript="sample",
                audio_path=str(audio),
            )
        )
        await db.commit()
    await post(
        c, "checkpoint", "a", "listening", material_id=5, index=2, source="exam", mode="intensive"
    )
    assert (await overview(c))["recommendation"]["kind"] != "resume"
    audio.touch()
    view = await overview(c)
    assert view["recommendation"]["kind"] == "resume"
    assert view["recommendation"]["path"].endswith("index=2")
    assert (await overview(c, audio=False))["recommendation"]["module"] != "listening"
    await post(c, "complete", "b", "listening", material_id=5, source="exam", mode="intensive")
    view = await overview(c)
    assert view["recommendation"]["kind"] != "resume"
    assert all(m["rate"] is None for m in view["metrics"])


async def test_beijing_day_and_non_overlapping_time():
    now = datetime(2026, 12, 15, 20, 1, tzinfo=UTC)
    assert str(study_date(now)) == "2026-12-16"
    assert str(study_date(now - timedelta(seconds=61))) == "2026-12-15"
    rows = [
        {"module": "writing", "id": str(i), "kind": "training", "duration_ms": 60000, "at": now}
        for i in range(2)
    ]
    assert practice_summary(rows, now) == {
        "active_days": 1,
        "practice_count": 2,
        "active_minutes": 1,
    }


async def test_launch_retry_and_source_evidence_not_limited_to_recent(env):
    c, _ = env
    await post(c, "step", "pair", material_id=0, activity_id="abc", step="pair", correct=False)
    await post(c, "step", "proof", material_id=0, activity_id="abc", step="evidence", correct=True)
    for i in range(9):
        await post(c, "view", "word-" + str(i), "wordbook", material_id=i)
    view = await overview(c, minutes=5, audio=False)
    task = view["recommendation"]
    assert task["module"] == "synonyms"
    assert task["evidence"][0]["id"] == "event:e:pair"
    assert all(r["module"] == "wordbook" for r in view["recent"])
    payload = {"id": task["id"], "level": "cet4", "action": "start"}
    headers = {"X-CET-Submission": "same-click"}
    a = await c.post(feedback, json=payload, headers=headers)
    b = await c.post(feedback, json=payload, headers=headers)
    assert a.is_success and a.json()["run_id"] == b.json()["run_id"]
    await configure(c, personalized=False)
    result = await overview(c, minutes=5, audio=False)
    assert not result["memories"] and result["recommendation"]["module"] == "coach"


async def test_unavailable_module_does_not_remove_remaining_observations(env, monkeypatch):
    c, _ = env

    def unavailable(*args):
        raise OSError("no such database")

    monkeypatch.setattr(trail, "_pronunciation", unavailable)
    monkeypatch.setattr(trail, "_assessments", lambda *a: None)
    await configure(c, focus=["pronunciation", "vocab"])
    await post(c, "complete", "one", "translation", mode="dialogue")
    data = await overview(c)
    assert data["warnings"] and data["recent"][0]["kind"] == "activity"
    assert "原文" not in str(data["recent"])
    assert all(
        t["module"] not in ("pronunciation", "assessment")
        for t in [data["recommendation"], *data["alternatives"]]
    )


async def test_manual_or_verified_word_is_not_an_unreachable_recommendation(env, monkeypatch):
    from backend.db.models import Review

    c, factory = env
    async with factory() as db:
        db.add(Book(id=1, code="cet4", name_zh="四级"))
        for i in (1, 2):
            db.add(
                Word(
                    id=i,
                    book_id=1,
                    list_no=1,
                    index_in_list=i,
                    en="test" + str(i),
                    zh="测试",
                    zh_full="测试",
                )
            )
        db.add(Review(user_id=1, word_id=1, flag=2))
        await db.commit()
    monkeypatch.setattr(personal.assessment, "verified_easy", lambda *a: {"test2"})
    for i in (1, 2):
        await post(
            c,
            "step",
            str(i),
            "dictation",
            material_id=i,
            step="recall",
            correct=False,
            assisted=False,
            skill="spelling",
        )
    assert (await overview(c))["recommendation"]["module"] != "dictation"


async def test_first_unassisted_recall_only_and_one_cross_day_result_per_task(env):
    c, factory = env
    async with factory() as db:
        db.add(Book(id=1, code="cet4", name_zh="四级"))
        db.add(Word(id=3, book_id=1, list_no=2, index_in_list=1, en="book", zh="书", zh_full="书"))
        await db.commit()

    async def recall(key, word, assisted, correct):
        await post(
            c,
            "step",
            key,
            "dictation",
            material_id=word,
            step="recall",
            correct=correct,
            assisted=assisted,
            skill="spelling",
        )

    await recall("miss", 3, False, False)
    task = (await overview(c))["recommendation"]
    assert task["module"] == "dictation"
    await c.post(feedback, json={"level": "cet4", "id": task["id"], "action": "start"})
    await recall("try", 3, False, True)
    async with factory() as db:
        rows = await db.scalars(select(LearningEvent))
        for row in rows:
            row.created_at -= timedelta(days=1)
        await db.commit()
    await recall("other", 4, False, True)
    await recall("help", 3, True, True)
    due = await overview(c)
    assert due["followups"][0]["status"] == "due" and due["recommendation"]["kind"] == "retest"
    await recall("today", 3, False, False)
    await recall("retry", 3, False, True)
    check = (await overview(c))["followups"][0]
    assert check["status"] == "verified" and "未答对" in check["result"]
