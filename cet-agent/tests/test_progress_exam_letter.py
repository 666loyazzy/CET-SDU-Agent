import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api.progress import router
from backend.db.models import Base, Book, Review, User, Word, WritingDiagnosis
from backend.db.session import get_session
from backend.writing.diagnosis import build_diagnosis

URL = "/api/progress/exam-letter?level=CET-6"


@pytest.fixture
async def api():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine)

    async def readonly():
        async with sessions() as session:
            await session.execute(text("PRAGMA query_only=ON"))
            yield session

    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.dependency_overrides[get_session] = readonly
    async with sessions() as db, httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield db, client
    await engine.dispose()


async def test_empty_and_invalid_level(api):
    _, client = api
    assert (await client.get(URL)).json() == {
        "level": "CET-6", "words": [], "grammar": [], "essays": 0
    }
    assert (await client.get(URL.replace("CET-6", "CET-5"))).status_code == 422


async def test_review_counts_scope_order_and_limit(api):
    db, client = api
    db.add_all([User(id=1), User(id=2), Book(id=4, code="cet4", name_zh="四级"),
                Book(id=6, code="cet6", name_zh="六级")])
    for i, (book, user, total, forgot, flag) in enumerate([
        (4, 1, 9, 9, 0), (6, 2, 9, 9, 0), (6, 1, 0, 0, 0), (6, 1, 9, 9, 2),
        (6, 1, 3, 0, 0), (6, 1, 1, 2, 0), (6, 1, 1, 1, 0), (6, 1, 8, 6, 0),
        (6, 1, 4, 3, 0), (6, 1, 3, 2, 0), (6, 1, 2, 1, 0), (6, 1, 4, 1, 0),
        (6, 1, 5, 1, 0),
    ], 1):
        db.add(Word(id=i, book_id=book, en=f"word{i}", zh="释义", zh_full="释义",
                    list_no=1, index_in_list=i))
        db.add(Review(word_id=i, user_id=user, total_num=total, forget_num=forgot, flag=flag))
    await db.commit()
    words = (await client.get(URL)).json()["words"]
    assert [w["word"] for w in words] == [f"word{i}" for i in range(7, 13)]
    assert words[1] == {"word": "word8", "meaning": "释义", "reviews": 8, "forget_rate": 0.75}
    assert (await client.get(URL.replace("CET-6", "CET-4"))).json()["words"][0]["word"] == "word1"


async def test_latest_essay_and_verified_grammar_only(api):
    db, client = api
    now = datetime.now(UTC)

    def add(i, essay, evidence, level="CET-6", route="stable_fusion", legacy=False):
        value = build_diagnosis(str(i), {"topic": "A day", "essay": essay, "level": level},
                                {"route": route, "evidence": evidence})
        if legacy:
            del value["groups"]
        db.add(WritingDiagnosis(id=str(i), level=level, snapshot_json=json.dumps(value),
                                created_at=now - timedelta(days=i)))

    def item(quote, explanation, category="grammar", polarity="limits"):
        return dict(quote=quote, explanation=explanation, category=category, polarity=polarity)

    tense = item("I go", "检查过去时态。")
    add(1, "Yesterday I go home. He go too.", [
        tense, tense, item("I go", "时态需调整"), item("He go", "主谓不一致"),
        item("He go", "冠词", polarity="supports"), item("Yesterday", "补充论点", "content"),
        item("He go", "结构", "coherence"), item("I go", "搭配", "vocabulary"),
        item("Yesterday", "文章结构松散，内容缺少论据。"),
    ])
    add(2, "Yesterday  I go home. He go too.", [item("He go", "冠词")])
    add(3, "Last week I go there.", [tense, item("not there", "冠词")], legacy=True)
    add(4, "I go home.", [])
    add(5, "I go home.", [tense])
    add(6, "I go somewhere.", [tense], level="CET-4")
    add(7, "I go away.", [tense], route="invalid")
    db.add(WritingDiagnosis(id="bad", level="CET-6", snapshot_json="{"))
    await db.commit()
    data = (await client.get(URL)).json()
    assert data["essays"] == 3
    assert data["grammar"] == [
        {"category": "时态", "count": 2, "example": "I go", "advice": "检查过去时态。"},
        {"category": "主谓一致", "count": 1, "example": "He go", "advice": "主谓不一致"},
    ]
