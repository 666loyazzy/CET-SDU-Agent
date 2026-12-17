"""Lightweight SQLite ALTER-based migrations.

SQLAlchemy's `create_all` only creates new tables — once a table exists,
adding a column needs an explicit ALTER. This module keeps a short list of
idempotent post-create-all fixups so both the FastAPI lifespan and the CLI
seed scripts converge on the same schema without needing Alembic.

Each fixup is safe to run repeatedly (PRAGMA-guarded).
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


async def apply_migrations(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        # listening_passages.tags_json — added after initial ship
        rows = (await conn.execute(text("PRAGMA table_info(listening_passages)"))).all()
        cols = {r[1] for r in rows}
        if rows and "tags_json" not in cols:
            await conn.execute(
                text("ALTER TABLE listening_passages ADD COLUMN tags_json TEXT")
            )

        # generated_listening_passages.audio_path — added when MiniMax TTS was wired in
        rows = (await conn.execute(text("PRAGMA table_info(generated_listening_passages)"))).all()
        cols = {r[1] for r in rows}
        if rows and "audio_path" not in cols:
            await conn.execute(
                text("ALTER TABLE generated_listening_passages ADD COLUMN audio_path VARCHAR(255)")
            )
        # generated_listening_passages.analysis_json — added when analysis chat panel was wired in
        if rows and "analysis_json" not in cols:
            await conn.execute(
                text("ALTER TABLE generated_listening_passages ADD COLUMN analysis_json TEXT")
            )
        if rows and "audio_segments_json" not in cols:
            await conn.execute(
                text("ALTER TABLE generated_listening_passages ADD COLUMN audio_segments_json TEXT")
            )
        if rows and "pool_hidden" not in cols:
            await conn.execute(
                text(
                    "ALTER TABLE generated_listening_passages "
                    "ADD COLUMN pool_hidden BOOLEAN NOT NULL DEFAULT 0"
                )
            )
        if rows:
            await conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS "
                    "ix_generated_listening_passages_pool_hidden "
                    "ON generated_listening_passages (pool_hidden)"
                )
            )

        # reading_exercises.pool_hidden — background candidate-pool rows stay
        # private until a request atomically claims them.
        rows = (await conn.execute(text("PRAGMA table_info(reading_exercises)"))).all()
        cols = {r[1] for r in rows}
        if rows and "pool_hidden" not in cols:
            await conn.execute(
                text(
                    "ALTER TABLE reading_exercises "
                    "ADD COLUMN pool_hidden BOOLEAN NOT NULL DEFAULT 0"
                )
            )
        if rows:
            await conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_reading_exercises_pool_hidden "
                    "ON reading_exercises (pool_hidden)"
                )
            )

        # The original listening-only collection is now the shared unknown-
        # word library.  Keep its table/data and add source metadata in place.
        rows = (await conn.execute(text("PRAGMA table_info(listening_saved_words)"))).all()
        cols = {r[1] for r in rows}
        if rows and "module" not in cols:
            await conn.execute(
                text(
                    "ALTER TABLE listening_saved_words "
                    "ADD COLUMN module VARCHAR(16) NOT NULL DEFAULT 'listening'"
                )
            )
        if rows and "example_translation" not in cols:
            await conn.execute(
                text(
                    "ALTER TABLE listening_saved_words "
                    "ADD COLUMN example_translation TEXT"
                )
            )
        if rows:
            await conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_listening_saved_words_module "
                    "ON listening_saved_words (module)"
                )
            )

        phrase_tables = (await conn.execute(text("""
            SELECT name FROM sqlite_master WHERE type = 'table' AND name IN (
                'phrase_practice_states', 'phrase_login_sessions', 'phrase_browser_states'
            )
        """))).all()
        if len(phrase_tables) == 3:
            # The existing browser cookie can still identify its progress at the time of upgrade.
            await conn.execute(text("""
                INSERT INTO phrase_browser_states (browser_key, book, revision, data_json)
                SELECT login.token_hash, progress.book, progress.revision, progress.data_json
                FROM phrase_practice_states AS progress
                JOIN phrase_login_sessions AS login ON login.user_id = progress.user_id
                WHERE login.expires_at > CAST(strftime('%s', 'now') AS INTEGER)
                ON CONFLICT (browser_key, book) DO UPDATE SET revision = excluded.revision, data_json = excluded.data_json
                WHERE phrase_browser_states.revision < excluded.revision
            """))
