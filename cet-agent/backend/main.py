"""FastAPI entrypoint for cet-agent."""

from __future__ import annotations

import logging
import re
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from backend.api.chat import router as chat_router
from backend.api.model_settings import router as model_settings_router, store as model_store
from backend.api.skills import router as skills_router
from backend.api.embeddings import router as embeddings_router
from backend.api.listening import router as listening_router
from backend.api.listening_practice import router as listening_practice_router
from backend.api.listening_coach import router as listening_coach_router
from backend.api.listening_evidence import router as listening_evidence_router
from backend.api.progress import router as progress_router
from backend.api.personal import router as personal_router
from backend.api.profile import router as profile_router
from backend.api.phrase_practice import router as phrase_practice_router
from backend.api.memory import router as memory_router
from backend.api.word_memory_agent import router as word_memory_agent_router
from backend.api.wrong_answer_diagnosis import router as wrong_answer_diagnosis_router
from backend.api.pronunciation import initialize as initialize_pronunciation, owner, router as pronunciation_router
from backend.api.word_pronunciation import initialize as initialize_word_pronunciation, router as word_pronunciation_router
from backend.api.reading import router as reading_router
from backend.api.saved_words import router as saved_words_router
from backend.api.speaking import router as speaking_router
from backend.api.speech import router as speech_router
from backend.api.timed_exam import router as timed_exam_router
from backend.api.translation import router as translation_router
from backend.api.translation_paths import router as translation_paths_router
from backend.api.vocab import router as vocab_router
from backend.api.vocab_assessment import router as vocab_assessment_router
from backend.api.vocab_syllabus import router as vocab_syllabus_router
from backend.api.vocab_data import router as vocab_data_router
from backend.api.writing import router as writing_router
from backend.config import PROJECT_ROOT, settings
from backend.db import Base, engine
from backend.db.migrate import apply_migrations
from backend.db.seed import seed_if_needed
from backend.vocab.assessment import initialize as initialize_vocab_assessment
from backend.listening.seed import seed_if_needed as listening_seed_if_needed
from backend.listening.pool import stop_worker as stop_listening_pool_worker
from backend.reading.pool import (
    stop_worker as stop_reading_pool_worker,
)
from backend.timed_exam.pool import (
    stop_worker as stop_timed_exam_pool_worker,
)

log = logging.getLogger("cet-agent.startup")


async def _ensure_vec_virtual_table() -> None:
    """Create the sqlite-vec kNN table keyed on embedding_items.id.

    Dim is baked into the virtual table at creation; if the configured
    embedding_dim later changes, insertion errors will surface — that's a
    signal to drop and re-backfill, which we don't automate to avoid
    silent data loss.
    """
    dim = settings.embedding_dim
    ddl = text(
        f"CREATE VIRTUAL TABLE IF NOT EXISTS vec_embedding_items "
        f"USING vec0(id INTEGER PRIMARY KEY, embedding FLOAT[{dim}])"
    )
    async with engine.begin() as conn:
        await conn.execute(ddl)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    model_store.load()
    initialize_pronunciation()
    initialize_word_pronunciation()
    initialize_vocab_assessment()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await apply_migrations(engine)
    await _ensure_vec_virtual_table()
    await seed_if_needed()
    await listening_seed_if_needed()
    log.info("db ready at %s (vec dim=%d)", settings.effective_database_url, settings.embedding_dim)
    try:
        yield
    finally:
        await stop_listening_pool_worker()
        await stop_reading_pool_worker()
        await stop_timed_exam_pool_worker()


app = FastAPI(title="CET Agent", version="2.1.0", lifespan=lifespan)

_BUILD_HASH = re.compile(r"-[A-Za-z0-9_-]{8,64}\.(?:js|css|woff2?|ttf|otf|svg|png|jpe?g|webp|avif|gif|glb|wasm)$")
_MEDIA_HASH = re.compile(r"[._-][a-fA-F0-9]{8,64}(?:\.min)?\.(?:png|jpe?g|webp|avif|gif|moc3|js)$")


@app.middleware("http")
async def cache_responses(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if request.method == "GET" and path in ("/vocab/", "/vocab/index.html"):
        # Establish one browser identity before parallel requests to independent modules.
        owner(request, response)
    content_type = response.headers.get("content-type", "").split(";", 1)[0].strip()
    policy = None
    if path == "/api" or path.startswith("/api/") or content_type == "text/event-stream":
        policy = "no-store"
    elif path in ("/", "/healthz", "/static", "/vocab"):
        policy = "no-store"
    elif path.startswith(("/static/", "/vocab/")):
        filename = path.rsplit("/", 1)[-1]
        if request.method not in ("GET", "HEAD") or response.status_code not in (200, 206, 304):
            policy = "no-store"
        elif (not filename or content_type == "text/html"
              or filename.endswith((".html", ".json", ".webmanifest"))):
            # HTML and model manifests must discover each new deployment.
            policy = "no-cache"
        elif (path.startswith("/vocab/assets/") and _BUILD_HASH.search(filename)
              or _MEDIA_HASH.search(filename)):
            policy = "public, max-age=31536000, immutable"
        else:
            # Unversioned textures/moc keep StaticFiles' ETag/Last-Modified.
            policy = "public, max-age=300, must-revalidate"
    if policy is not None:
        response.headers["Cache-Control"] = policy
        for header in ("Pragma", "Expires"):
            if header in response.headers:
                del response.headers[header]
    if policy == "no-store":
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


app.include_router(chat_router, prefix="/api")
app.include_router(model_settings_router, prefix="/api")
app.include_router(skills_router, prefix="/api")
app.include_router(vocab_router, prefix="/api")
app.include_router(phrase_practice_router, prefix="/api")
app.include_router(vocab_assessment_router, prefix="/api")
app.include_router(vocab_syllabus_router, prefix="/api")
app.include_router(vocab_data_router, prefix="/api")
app.include_router(embeddings_router, prefix="/api")
app.include_router(listening_router, prefix="/api")
app.include_router(listening_practice_router, prefix="/api")
app.include_router(listening_coach_router, prefix="/api")
app.include_router(listening_evidence_router, prefix="/api")
app.include_router(speech_router, prefix="/api")
app.include_router(speaking_router, prefix="/api")
app.include_router(pronunciation_router, prefix="/api")
app.include_router(word_pronunciation_router, prefix="/api")
app.include_router(writing_router, prefix="/api")
app.include_router(progress_router, prefix="/api")
app.include_router(personal_router, prefix="/api")
app.include_router(profile_router, prefix="/api")
app.include_router(memory_router, prefix="/api")
app.include_router(word_memory_agent_router, prefix="/api")
app.include_router(wrong_answer_diagnosis_router, prefix="/api")
app.include_router(reading_router, prefix="/api")
app.include_router(saved_words_router, prefix="/api")
app.include_router(timed_exam_router, prefix="/api")
app.include_router(translation_router, prefix="/api")
app.include_router(translation_paths_router, prefix="/api")


FRONTEND_DIR: Path = PROJECT_ROOT / "frontend"


@app.get("/")
async def index() -> RedirectResponse:
    # Chat lives inside the Vue SPA at /vocab/#/. Canonical URLs are all
    # /vocab/#/* so hash-only nav between tabs stays instant.
    return RedirectResponse(url="/vocab/#/", status_code=302)


@app.get("/favicon.ico")
async def favicon() -> Response:
    return Response(status_code=204)


@app.get("/healthz")
async def healthz() -> dict:
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "skill_md": str(settings.skill_md_path),
        "skill_md_exists": settings.skill_md_path.exists(),
    }


app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")

VOCAB_DIST = FRONTEND_DIR / "vocab"
if VOCAB_DIST.exists():
    app.mount("/vocab", StaticFiles(directory=VOCAB_DIST, html=True), name="vocab")


def run() -> None:
    """Convenience runner: `python -m backend.main` or `uv run python -m backend.main`."""
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        reload_dirs=[
            str(PROJECT_ROOT / "backend"),
            str(PROJECT_ROOT / "frontend" / "static"),
            str(PROJECT_ROOT / "skill"),
        ],
    )


if __name__ == "__main__":
    run()
