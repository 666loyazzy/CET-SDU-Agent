"""Seed listening passages + questions from `settings.listening_root`.

Idempotent per (level, set_no): if any passages already exist for a set we
skip it, unless `force=True`, in which case we wipe + reload. Answers get
merged fresh on every reload so the user can drop `答案.txt` into an exam
dir and re-run this to backfill.

The vector-side backfill is separate; run `python -m backend.listening.embedding_backfill`
after seeding (task #5).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
from pathlib import Path, PureWindowsPath

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.db.models import ListeningPassage, ListeningQuestion
from backend.db.session import async_session_factory
from backend.listening.parser import parse_exam_set

log = logging.getLogger("cet-agent.listening.seed")


async def _seed_one(session: AsyncSession, exam_dir: Path, force: bool) -> None:
    parsed = parse_exam_set(exam_dir)
    meta = parsed["meta"]
    level = meta["level"]
    set_no = meta["set_no"]

    existing = (await session.scalars(
        select(ListeningPassage).where(
            ListeningPassage.level == level, ListeningPassage.set_no == set_no
        )
    )).all()
    if existing and not force:
        # Rebind bundled recordings after a project move without replacing
        # questions, bookmarks, timestamps, or custom recordings.
        audio = Path(parsed["audio_path"]).resolve()
        for row in existing:
            if (
                row.exam_year == meta["exam_year"]
                and row.exam_month == meta["exam_month"]
                and PureWindowsPath(row.audio_path).name == audio.name
                and row.audio_path != str(audio)
                and audio.is_file()
            ):
                row.audio_path = str(audio)
        log.info("keep %s set %d (%d passages)", level, set_no, len(existing))
        return
    if existing:
        await session.execute(
            delete(ListeningPassage).where(
                ListeningPassage.level == level, ListeningPassage.set_no == set_no
            )
        )
        await session.flush()

    for p in parsed["passages"]:
        passage = ListeningPassage(
            level=level,
            exam_year=meta["exam_year"],
            exam_month=meta["exam_month"],
            set_no=set_no,
            section=p["section"],
            index_in_section=p["index_in_section"],
            transcript=p["transcript"],
            speakers=p["speakers"],
            audio_path=parsed["audio_path"],
        )
        session.add(passage)
        await session.flush()
        for q in p["questions"]:
            session.add(
                ListeningQuestion(
                    passage_id=passage.id,
                    q_no=q["q_no"],
                    stem=q["stem"],
                    options_json=json.dumps(q["options"], ensure_ascii=False),
                    answer=q.get("answer"),
                )
            )
    log.info(
        "seed %s set %d: %d passages / %d questions",
        level, set_no, len(parsed["passages"]),
        sum(len(p["questions"]) for p in parsed["passages"]),
    )


async def seed_if_needed(force: bool = False) -> None:
    root = settings.listening_root
    if not root.exists():
        log.info("listening root %s missing, skipping seed", root)
        return
    async with async_session_factory() as session:
        for level_dir in sorted(root.iterdir()):
            if not level_dir.is_dir() or level_dir.name not in ("四级", "六级"):
                continue
            for exam_dir in sorted(level_dir.iterdir()):
                if not exam_dir.is_dir():
                    continue
                try:
                    await _seed_one(session, exam_dir, force)
                except Exception:
                    log.exception("failed to seed %s", exam_dir)
        await session.commit()


async def _ensure_schema() -> None:
    from backend.db import Base, engine
    from backend.db.migrate import apply_migrations
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await apply_migrations(engine)


def _cli() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="wipe + reload existing sets")
    args = ap.parse_args()

    async def _main() -> None:
        await _ensure_schema()
        await seed_if_needed(force=args.force)

    asyncio.run(_main())


if __name__ == "__main__":
    _cli()
