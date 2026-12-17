"""Adding the colleague's diagnosis table preserves populated local databases."""

from sqlalchemy import inspect, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.db.migrate import apply_migrations
from backend.db.models import (
    Base,
    LearningMemory,
    ReadingAttempt,
    ReadingExercise,
    User,
    WrongAnswerDiagnosis,
)


async def test_additive_startup_preserves_attempts_and_dismissed_memories(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'existing.db'}")
    previous_tables = [table for table in Base.metadata.sorted_tables
                       if table.name != WrongAnswerDiagnosis.__tablename__]
    try:
        async with engine.begin() as connection:
            await connection.run_sync(lambda conn: Base.metadata.create_all(conn, tables=previous_tables))
            assert not await connection.run_sync(lambda conn: inspect(conn).has_table("wrong_answer_diagnoses"))

        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with sessions() as session:
            session.add(User(id=1, name="existing learner"))
            session.add(ReadingExercise(id=11, source="ai", level="cet4", exercise_type="careful_reading",
                                        title="Original", instruction="Read", content_json='{"passages": []}'))
            session.add(ReadingAttempt(id="original-attempt", user_id=1, exercise_id=11,
                                       payload_json='{"answers": {"46": "A"}}',
                                       result_json='{"correct": 0}', duration_ms=12345))
            session.add(LearningMemory(id="original-attempt", user_id=1, level="cet4",
                                       exercise_type="careful_reading", source_hash="previous-source",
                                       data_json='{"summary": "Existing cue", "focus": "paraphrase"}',
                                       dismissed=True))
            await session.commit()
            before = {
                model.__tablename__: (await session.execute(select(model.__table__))).mappings().all()
                for model in (User, ReadingExercise, ReadingAttempt, LearningMemory)
            }

        # Match startup order; running it twice must also be safe.
        for _ in range(2):
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
            await apply_migrations(engine)

        async with sessions() as session:
            for model in (User, ReadingExercise, ReadingAttempt, LearningMemory):
                after = (await session.execute(select(model.__table__))).mappings().all()
                assert after == before[model.__tablename__]
            session.add(WrongAnswerDiagnosis(module="reading", attempt_id="original-attempt", q_no=46,
                                             data_json='{"summary": "Supplemental report"}'))
            await session.commit()
            assert len((await session.scalars(select(WrongAnswerDiagnosis))).all()) == 1
            memory = await session.get(LearningMemory, "original-attempt")
            assert memory.dismissed is True
    finally:
        await engine.dispose()
