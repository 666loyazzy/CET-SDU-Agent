from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from backend.db.models import ListeningPassage
from backend.listening import seed


async def test_relocation_preserves_passages_and_ignores_other_recordings(tmp_path, monkeypatch):
    audio = tmp_path / "set1.mp3"
    audio.touch()
    meta = dict(level="cet4", set_no=1, exam_year=2025, exam_month=12)
    monkeypatch.setattr(seed, "parse_exam_set", lambda _: {"meta": meta, "audio_path": str(audio)})
    engine = create_async_engine("sqlite+aiosqlite://")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(ListeningPassage.__table__.create)
        async with AsyncSession(engine, expire_on_commit=False) as db:
            rows = [
                ListeningPassage(**meta, section="news", index_in_section=i,
                                 transcript="existing", audio_start_sec=42, audio_path=path)
                for i, path in enumerate([r"C:\old\set1.mp3", "/old/set1.mp3", "/old/custom.mp3"])
            ]
            rows[1].exam_year = 2024
            db.add_all(rows)
            await db.commit()
            ids = [r.id for r in rows]
            for _ in range(2):
                await seed._seed_one(db, tmp_path, force=False)
                await db.commit()
                for r in rows:
                    await db.refresh(r)
                assert [r.id for r in rows] == ids
                assert [r.audio_path for r in rows] == [str(audio.resolve()), "/old/set1.mp3", "/old/custom.mp3"]
                assert all(r.audio_start_sec == 42 and r.transcript == "existing" for r in rows)
    finally:
        await engine.dispose()
