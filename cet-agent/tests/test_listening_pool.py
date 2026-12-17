import json

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import listening as listening_api
from backend.db.models import (
    Base,
    GeneratedListeningPassage,
    GeneratedListeningQuestion,
    ListeningGenerationPool,
)
from backend.listening import pool
from backend.db.session import get_session
from backend import generation_guard
from backend.config import Settings


@pytest.fixture(autouse=True)
def configured_generation(monkeypatch):
    monkeypatch.setattr(generation_guard, "settings", Settings(_env_file=None, openai_api_key="pool-test-key"))
    monkeypatch.setattr(generation_guard, "_blocked", None)


@pytest.mark.asyncio
async def test_candidate_pool_keeps_one_item_and_refills_after_claim(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.execute(text("PRAGMA foreign_keys=ON"))
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(pool, "async_session_factory", sessions)

    builds = 0

    async def fake_build(session, *, level, section, topic_tag, scene_hint, pool_hidden):
        nonlocal builds
        builds += 1
        passage = GeneratedListeningPassage(
            level=level,
            section=section,
            index_in_section=0,
            transcript=f"Candidate {builds} about {topic_tag}.",
            speakers="single",
            tags_json=json.dumps([topic_tag], ensure_ascii=False),
            model_name="test",
            pool_hidden=pool_hidden,
        )
        session.add(passage)
        await session.flush()
        question = GeneratedListeningQuestion(
            passage_id=passage.id,
            q_no=1,
            stem="What is the passage about?",
            options_json=json.dumps({"A": "A", "B": "B", "C": "C", "D": "D"}),
            answer="A",
        )
        session.add(question)
        await session.commit()
        return passage, [question]

    monkeypatch.setattr(pool, "build_generated_passage", fake_build)
    key = pool.PoolKey("cet4", "news", "科技")

    await pool.refill_candidate(key)
    await pool.refill_candidate(key)
    assert builds == 1

    async with sessions() as session:
        assert await session.scalar(
            select(func.count()).select_from(ListeningGenerationPool)
        ) == 1
        assert await session.scalar(
            select(func.count())
            .select_from(GeneratedListeningPassage)
            .where(GeneratedListeningPassage.pool_hidden.is_(True))
        ) == 1
        claimed = await pool.claim_candidate(
            session, level="cet4", section="news", topic_tag="科技"
        )
        assert claimed is not None
        passage, questions = claimed
        assert passage.pool_hidden is False
        assert passage.index_in_section == 1
        assert questions[0].answer == "A"

    await pool.refill_candidate(key)
    assert builds == 2
    async with sessions() as session:
        hidden = await session.scalar(
            select(func.count())
            .select_from(GeneratedListeningPassage)
            .where(GeneratedListeningPassage.pool_hidden.is_(True))
        )
        visible = await session.scalar(
            select(func.count())
            .select_from(GeneratedListeningPassage)
            .where(GeneratedListeningPassage.pool_hidden.is_(False))
        )
        assert (hidden, visible) == (1, 1)

    await engine.dispose()


@pytest.mark.asyncio
async def test_pool_keys_separate_level_section_and_topic():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async with sessions() as session:
        session.add_all([
            ListeningGenerationPool(
                level="cet4", section="news", topic_key="科技", status="empty"
            ),
            ListeningGenerationPool(
                level="cet4", section="passage", topic_key="科技", status="empty"
            ),
            ListeningGenerationPool(
                level="cet6", section="news", topic_key="科技", status="empty"
            ),
            ListeningGenerationPool(
                level="cet4", section="news", topic_key="教育", status="empty"
            ),
        ])
        await session.commit()
        rows = await pool.pool_status(session, level="cet4", section="news")
        assert {(row["topic_tag"], row["status"]) for row in rows} == {
            ("科技", "empty"),
            ("教育", "empty"),
        }

    await engine.dispose()


@pytest.mark.asyncio
async def test_hidden_candidates_do_not_appear_until_pool_claim(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async with sessions() as session:
        visible = GeneratedListeningPassage(
            level="cet4", section="news", index_in_section=1,
            transcript="Visible.", speakers="single", model_name="test",
            pool_hidden=False,
        )
        hidden = GeneratedListeningPassage(
            level="cet4", section="news", index_in_section=0,
            transcript="Hidden.", speakers="single", model_name="test",
            pool_hidden=True,
        )
        session.add_all([visible, hidden])
        await session.flush()
        options = json.dumps({"A": "A", "B": "B", "C": "C", "D": "D"})
        session.add_all([
            GeneratedListeningQuestion(
                passage_id=visible.id, q_no=1, stem="Visible?",
                options_json=options, answer="A",
            ),
            GeneratedListeningQuestion(
                passage_id=hidden.id, q_no=1, stem="Hidden?",
                options_json=options, answer="A",
            ),
            ListeningGenerationPool(
                level="cet4", section="news", topic_key="科技",
                status="ready", passage_id=hidden.id,
            ),
        ])
        await session.commit()

    app = FastAPI()
    app.include_router(listening_api.router, prefix="/api")
    monkeypatch.setattr(listening_api, "schedule_refill", lambda **kwargs: None)

    async def db():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = db
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        items = (await client.get("/api/listening/generated")).json()
        assert [item["transcript"] for item in items] == ["Visible."]
        status = (await client.get(
            "/api/listening/generated/pool/status?level=cet4&section=news"
        )).json()
        assert status[0]["has_candidate"] is True
        claimed = await client.post("/api/listening/generated", json={
            "level": "cet4", "section": "news", "topic_tag": "科技",
        })
        assert claimed.status_code == 200
        assert claimed.json()["pool_hit"] is True
        assert claimed.json()["transcript"] == "Hidden."
        assert claimed.json()["questions"][0]["answer"] is None
        items = (await client.get("/api/listening/generated")).json()
        assert {item["transcript"] for item in items} == {"Visible.", "Hidden."}

    await engine.dispose()
