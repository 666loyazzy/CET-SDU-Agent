import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api.progress import get_sessions
from backend.api.vocab_syllabus import syllabus_stats
from backend.db.models import Book, PracticeSession, ReadingExercise, Review, Word
from backend.progress import log_session


@pytest.mark.asyncio
async def test_level_is_resolved_before_recent_limit_and_old_reading_records_are_visible():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(PracticeSession.__table__.create)
            await conn.run_sync(ReadingExercise.__table__.create)
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            db.add(ReadingExercise(id=7, level="cet6", source="exam", exercise_type="careful_reading",
                                   title="Sample", instruction="", content_json="{}"))
            await log_session(db, "reading", meta={"exercise_id": 7})
            await log_session(db, "writing", meta={"level": "CET-6"})
            await log_session(db, "listening", meta={"level": "cet4"})
            await log_session(db, "speaking", meta={"level": "cet4"})
            await log_session(db, "writing", meta={"level": "CET-6"}, user_id=2)
            bad = await log_session(db, "reading")
            bad.meta_json = "{bad"
            await db.commit()
            result = await get_sessions(level="cet6", limit=2, session=db)
            assert [r["module"] for r in result["sessions"]] == ["writing", "reading"]
            assert result["sessions"][1]["meta"]["level"] == "cet6"
            assert (await get_sessions(level="cet4", module="speaking", session=db))["count"] == 1
            assert (await get_sessions(level="cet4", module="reading", session=db))["count"] == 0
            assert (await get_sessions(session=db))["count"] == 5
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_shared_headword_counts_once_in_syllabus_and_only_in_the_practiced_book():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as conn:
            for model in (Book, Word, Review):
                await conn.run_sync(model.__table__.create)
        async with async_sessionmaker(engine)() as db:
            for i in (4, 6):
                db.add(Book(id=i, code=f"cet{i}", name_zh=str(i)))
                db.add(Word(id=i, book_id=i, en="abandon", zh="放弃", zh_full="放弃", list_no=1, index_in_list=1))
            db.add(Review(user_id=1, word_id=4, flag=2))
            await db.commit()
            four = await syllabus_stats(book="cet4", session=db)
            six = await syllabus_stats(book="cet6", session=db)
            assert four["mastered"] == six["mastered"] == 1
            assert four["book_progress"] == {"mastered": 1, "total": 1}
            assert six["book_progress"] == {"mastered": 0, "total": 1}
    finally:
        await engine.dispose()


def test_chat_and_specialized_practice_share_reading_and_writing_limits():
    from backend.agent.prompts import build_system_prompt
    from backend.reading.schemas import WORD_COUNT_RANGES
    from backend.writing.rubric import WORD_RANGES

    reading = build_system_prompt("reading")
    for (book, _), (minimum, maximum) in WORD_COUNT_RANGES.items():
        assert f"CET-{book[-1]}: **{minimum}–{maximum} words" in reading
    writing = build_system_prompt("writing")
    for level, (minimum, maximum) in WORD_RANGES.items():
        assert f"{level} writing: {minimum}–{maximum} words" in writing
