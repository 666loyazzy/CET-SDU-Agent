"""Private single-word practice, evidence-bound coaching and comparable memory."""

from __future__ import annotations

import asyncio
import json
import sqlite3
import time
from contextlib import contextmanager
from typing import Literal
from uuid import uuid4

import httpx
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi.responses import FileResponse, Response
from openai import AsyncOpenAI

from backend.agent.text_client import text_client
from pydantic import BaseModel, ConfigDict, Field

from backend.agent.openai_compat import chat_completion_controls
from backend.api.pronunciation import owner, root, uploaded
from backend.config import settings
from backend.word_pronunciation_harness import (
    WordAnalysisHarness,
    comparable_word_history,
    evidence_facts,
    fallback_advice,
    load_skills,
    update_word_memory,
    validate_advice,
)
from speech_service.word_catalog import catalog, detail, reference_path

router = APIRouter(prefix="/pronunciation", tags=["word-pronunciation"])
QUEUE = asyncio.Semaphore(2)
Book = Literal["cet4", "cet6"]


@contextmanager
def database():
    with sqlite3.connect(root() / "words.sqlite3", timeout=10) as db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS word_practices (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, word TEXT NOT NULL, book TEXT NOT NULL,
            created REAL NOT NULL, status TEXT NOT NULL, result TEXT, error TEXT,
            media_type TEXT NOT NULL, memory_eligible INTEGER NOT NULL DEFAULT 1)""")
        db.execute("CREATE INDEX IF NOT EXISTS word_owner ON word_practices(owner,created)")
        db.execute("""CREATE TABLE IF NOT EXISTS word_preferences (
            owner TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 1,
            goal TEXT NOT NULL DEFAULT '', since REAL NOT NULL DEFAULT 0)""")
        db.execute("""CREATE TABLE IF NOT EXISTS word_coaching (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, practice TEXT NOT NULL,
            created REAL NOT NULL, question TEXT NOT NULL, result TEXT NOT NULL)""")
        yield db


def audio_path(practice_id: str):
    return root() / ("word-" + practice_id + ".audio")


def initialize():
    with database() as db:
        db.execute(
            "UPDATE word_practices SET status='failed',error='服务已重启，请重新提交录音。' WHERE status IN ('queued','processing')"
        )
        cutoff = time.time() - 30 * 86400
        for row in db.execute(
            "SELECT id FROM word_practices WHERE created<?", (cutoff,)
        ).fetchall():
            audio_path(row["id"]).unlink(missing_ok=True)
            db.execute("DELETE FROM word_coaching WHERE practice=?", (row["id"],))
        db.execute("DELETE FROM word_practices WHERE created<?", (cutoff,))


def practice(practice_id: str, user: str) -> dict:
    with database() as db:
        row = db.execute(
            "SELECT * FROM word_practices WHERE id=? AND owner=?", (practice_id, user)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "练习不存在或已删除。")
    return dict(row)


def unpack(row: dict) -> dict:
    result = json.loads(row["result"]) if row.get("result") else {}
    return {
        "id": row["id"],
        "word": row["word"],
        "book": row["book"],
        "created_at": row["created"],
        "status": row["status"],
        "trace": result.get("trace", []),
        "result": result if row["status"] == "completed" else None,
        "error": row.get("error"),
        "audio_url": f"/api/pronunciation/word-practices/{row['id']}/audio",
        "comparison": result.get("comparison"),
    }


def preference_key(user: str, book: Book | None) -> str:
    # Existing unscoped preferences are the defaults until the learner customizes a book.
    return f"{user}:{book}" if book else user


def preferences(user: str, book: Book | None = None) -> dict:
    with database() as db:
        key = preference_key(user, book)
        row = db.execute(
            "SELECT * FROM word_preferences WHERE owner IN (?, ?) ORDER BY owner=? DESC LIMIT 1",
            (user, key, key),
        ).fetchone()
    return dict(row) if row else {"enabled": 1, "goal": "", "since": 0}


def memory(user: str, book: Book | None = None) -> dict:
    prefs = preferences(user, book)
    projection = {"enabled": bool(prefs["enabled"]), "facts": []}
    output = {**projection, "goal": prefs["goal"], "patterns": [], "review_words": []}
    if not projection["enabled"]:
        return output
    with database() as db:
        rows = db.execute(
            """SELECT * FROM word_practices WHERE owner=? AND memory_eligible=1
            AND status='completed' AND created>=? AND (? IS NULL OR book=?) ORDER BY created DESC LIMIT 100""",
            (user, prefs["since"], book, book),
        ).fetchall()
    latest, patterns = {}, {}
    for row in reversed(rows):
        result = json.loads(row["result"])
        projection = update_word_memory(projection, result, row["id"])
        for fact in projection["facts"]:
            if fact["source_id"] == row["id"]:
                fact["created_at"] = row["created"]
                fact["book"] = row["book"]
                fact["word"] = row["word"]
        if result.get("score", {}).get("status") == "scored":
            latest[row["word"]] = (row, result)
    selected = {fact["source_id"] for fact in projection["facts"]}
    for row in rows:
        if row["id"] not in selected:
            continue
        result = json.loads(row["result"])
        for component in result.get("score", {}).get("components", []):
            value = component.get("value")
            if isinstance(value, (float, int)) and value < 75:
                item = patterns.setdefault(
                    component["code"],
                    {
                        "code": component["code"],
                        "label": component["label"],
                        "count": 0,
                        "source_ids": [],
                    },
                )
                item["count"] += 1
                item["source_ids"].append(row["id"])
    review = []
    for word, (row, result) in latest.items():
        total = result["score"]["total"]
        if total < 80:
            item = detail(word, row["book"])
            review.append(
                {
                    **item,
                    "word": word,
                    "book": row["book"],
                    "score": total,
                    "source_id": row["id"],
                    "reason": result.get("coaching", {}).get("summary", "听示范后再跟读一次。"),
                }
            )
    return {
        **output,
        "facts": projection["facts"],
        "patterns": sorted(patterns.values(), key=lambda p: -p["count"]),
        "review_words": sorted(review, key=lambda r: r["score"])[:24],
    }


@router.get("/words")
def words(
    book: Book = "cet4",
    q: str = Query("", max_length=80),
    page: int = Query(1, ge=1),
    page_size: int = Query(48, ge=1, le=100),
    focus: Literal["all", "difficult"] = "all",
    user: str = Depends(owner),
):
    query = q.strip().lower()
    selected = (
        {item["en"] for item in memory(user, book)["review_words"]} if focus == "difficult" else None
    )
    items = [
        item
        for item in catalog().values()
        if book in item["books"]
        and (not query or query in item["en"] or query in item["zh"])
        and (selected is None or item["en"] in selected)
    ]
    if query:
        items.sort(
            key=lambda item: (item["en"] != query, not item["en"].startswith(query), item["en"])
        )
    begin = (page - 1) * page_size
    return {
        "items": [detail(item["en"], book) for item in items[begin : begin + page_size]],
        "total": len(items),
        "page": page,
        "page_size": page_size,
        "book": book,
    }


@router.get("/words/{word}")
def word_detail(word: str, book: Book = "cet4"):
    item = detail(word, book)
    if not item or book not in item["books"]:
        raise HTTPException(404, "词库中没有这个单词。")
    return item


@router.get("/word-references/{word}")
def reference_audio(word: str):
    item = detail(word)
    if not item or not item["reference_available"]:
        raise HTTPException(404, "这个单词的示范音频暂不可用。")
    return FileResponse(
        reference_path(item),
        media_type="audio/flac",
        headers={
            "Cache-Control": "public,max-age=86400",
            "ETag": '"' + item["reference_sha256"] + '"',
        },
    )


@router.get("/word-memory")
def get_memory(user: str = Depends(owner), book: Book | None = None):
    return memory(user, book)


class MemoryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool | None = None
    goal: str | None = Field(None, max_length=300)
    clear: bool = False


@router.put("/word-memory")
def set_memory(body: MemoryInput, user: str = Depends(owner), book: Book | None = None):
    previous = preferences(user, book)
    enabled = previous["enabled"] if body.enabled is None else int(body.enabled)
    clear = body.clear or not enabled
    since = time.time() if clear or enabled != previous["enabled"] else previous["since"]
    goal = previous["goal"] if body.goal is None else body.goal.strip()
    with database() as db:
        db.execute(
            "INSERT OR REPLACE INTO word_preferences VALUES(?,?,?,?)",
            (preference_key(user, book), enabled, goal, since),
        )
        if book is None and body.enabled is not None:
            # A legacy client toggles the whole account, including customized books.
            db.execute(
                "UPDATE word_preferences SET enabled=? WHERE owner IN (?, ?)",
                (enabled, preference_key(user, "cet4"), preference_key(user, "cet6")),
            )
        if clear:
            db.execute(
                "UPDATE word_practices SET memory_eligible=0 WHERE owner=? AND (? IS NULL OR book=?)",
                (user, book, book),
            )
    return memory(user, book)


@router.get("/word-practices")
def histories(word: str = "", book: Book | None = None, user: str = Depends(owner)):
    clauses, values = ["owner=?"], [user]
    if word:
        clauses.append("word=?")
        values.append(word.strip().lower())
    if book:
        clauses.append("book=?")
        values.append(book)
    where = " AND ".join(clauses)
    with database() as db:
        rows = db.execute(
            "SELECT * FROM word_practices WHERE " + where + " ORDER BY created DESC LIMIT 30",
            values,
        ).fetchall()
        total = db.execute("SELECT COUNT(*) FROM word_practices WHERE " + where, values).fetchone()[
            0
        ]
    return {"items": [unpack(dict(row)) for row in rows], "total": total}


@router.get("/word-practices/{practice_id}")
def get_practice(practice_id: str, user: str = Depends(owner)):
    return unpack(practice(practice_id, user))


@router.get("/word-practices/{practice_id}/audio")
def practice_audio(practice_id: str, user: str = Depends(owner)):
    row = practice(practice_id, user)
    if not audio_path(practice_id).exists():
        raise HTTPException(404, "录音已过期。")
    return FileResponse(
        audio_path(practice_id), media_type=row["media_type"], headers={"Cache-Control": "no-store"}
    )


@router.delete("/word-practices/{practice_id}")
def delete_practice(practice_id: str, user: str = Depends(owner)):
    practice(practice_id, user)
    with database() as db:
        db.execute("DELETE FROM word_coaching WHERE practice=? AND owner=?", (practice_id, user))
        db.execute("DELETE FROM word_practices WHERE id=? AND owner=?", (practice_id, user))
    audio_path(practice_id).unlink(missing_ok=True)
    return {"deleted": True}


def persist(practice_id: str, **values):
    allowed = {"status", "result", "error"}
    if not values or set(values) - allowed:
        raise ValueError("Invalid practice fields")
    with database() as db:
        db.execute(
            "UPDATE word_practices SET " + ",".join(key + "=?" for key in values) + " WHERE id=?",
            [*values.values(), practice_id],
        )


async def measure(data: bytes, word: str, on_trace) -> dict:
    try:
        async with httpx.AsyncClient(timeout=180, trust_env=False) as client, client.stream(
            "POST",
            settings.pronunciation_service_url.rstrip("/") + "/word-analyze-stream",
            data={"word": word},
            files={"file": ("recording.audio", data, "application/octet-stream")},
        ) as upstream:
            upstream.raise_for_status()
            event, result = "", None
            async for line in upstream.aiter_lines():
                if line.startswith("event: "):
                    event = line[7:]
                elif line.startswith("data: "):
                    payload = json.loads(line[6:])
                    if event == "trace":
                        on_trace(payload["trace"])
                    elif event == "result":
                        result = payload
                    elif event == "error":
                        raise HTTPException(422, payload["message"])
            if result is None:
                raise HTTPException(503, "本次分析没有完成，请重新提交。")
            return result
    except httpx.HTTPError as exc:
        raise HTTPException(503, "发音分析服务暂不可用，请稍后重试。") from exc


async def coaching(
    result: dict, user: str, question: str, on_trace=None, *, book: Book | None = None
) -> tuple[dict, list]:
    harness = WordAnalysisHarness(
        on_trace,
        stages=("coach.evidence", "coach.generate", "coach.validate"),
        skill="english-word-coach",
    )
    facts = harness.run("coach.evidence", lambda: evidence_facts(result))
    harness.begin("coach.generate")
    instruction, digest, versions = load_skills()
    raw, source = None, "local"
    route = settings.text_model("pronunciation")
    key = route.api_key
    if key:
        try:
            learning = memory(user, book)
            evidence = {
                "word": result.get("word"),
                "facts": facts,
                "score": result.get("score"),
                "memory": {key: learning[key] for key in ("enabled", "goal", "facts", "patterns")},
                "question": question,
            }
            async with text_client(route, AsyncOpenAI, timeout=30) as client:
                response = await client.chat.completions.create(
                    model=route.model,
                    messages=[
                        {"role": "system", "content": instruction},
                        {"role": "user", "content": json.dumps(evidence, ensure_ascii=False)},
                    ],
                    **chat_completion_controls(
                        model=route.model, base_url=route.base_url, max_tokens=1200, json_mode=True,
                    ),
                )
            raw = response.choices[0].message.content
            source = "model"
        except Exception:  # noqa: BLE001 - provider failures use the deterministic advice path
            source = "local"
    if not raw:
        source = "local"
    harness.end()
    harness.begin("coach.validate")
    try:
        advice = validate_advice(raw, result) if raw else fallback_advice(result)
    except (ValueError, TypeError):
        advice, source = fallback_advice(result), "guarded"
    harness.end(status="warning" if source == "guarded" else "completed")
    harness.complete()
    return {
        **advice.model_dump(),
        "source": source,
        "skill_version": digest,
        "skills": versions,
    }, harness.trace


async def run_analysis(practice_id: str, user: str, data: bytes, word: str, book: Book):
    trace = []

    def publish(current):
        nonlocal trace
        trace = current
        persist(
            practice_id, result=json.dumps({"trace": trace}, ensure_ascii=False, allow_nan=False)
        )

    try:
        async with QUEUE:
            # A queued practice may have been deleted while another analysis ran.
            practice(practice_id, user)
            persist(practice_id, status="processing")
            result = await measure(data, word, publish)
            measured_trace = list(result.get("trace", trace))
            advice, coach_trace = await coaching(
                result, user, "这次跟读优先练什么？",
                lambda rows: publish(measured_trace + rows), book=book,
            )
            result["coaching"] = advice
            prior = comparable_word_history(memory(user, book), result)
            if prior:
                result["comparison"] = {
                    "previous_id": prior[0]["source_id"],
                    "previous_score": prior[0]["total"],
                    "change": round(result["score"]["total"] - prior[0]["total"], 1),
                }
            memory_harness = WordAnalysisHarness(
                lambda rows: publish(measured_trace + coach_trace + rows),
                stages=("memory.update",),
                skill="english-word-memory",
            )
            memory_harness.begin("memory.update")
            # The persistent practice is the source of the memory projection. It is committed below.
            update_word_memory(memory(user, book), result, practice_id)
            memory_harness.end()
            memory_harness.complete()
            result["trace"] = measured_trace + coach_trace + memory_harness.trace
            persist(
                practice_id,
                status="completed",
                result=json.dumps(result, ensure_ascii=False, allow_nan=False),
            )
    except Exception as exc:  # noqa: BLE001 - background jobs must persist a terminal outcome
        message = (
            str(exc.detail)
            if isinstance(exc, HTTPException)
            else "本次分析未完成，请完整跟读后重试。"
        )
        persist(practice_id, status="failed", error=message)


@router.post("/word-analyses", status_code=202)
async def analyze_word(
    background: BackgroundTasks,
    file: UploadFile = File(...),  # noqa: B008 - FastAPI dependency marker
    word: str = Form(...),
    book: Book = Form("cet4"),  # noqa: B008 - FastAPI dependency marker
    read_confirmed: bool = Form(False),
    user: str = Depends(owner),
):
    item = detail(word, book)
    if not item or book not in item["books"]:
        raise HTTPException(404, "请选择当前词库中的单词。")
    if not item["reference_available"]:
        raise HTTPException(422, "这个单词的示范正在准备，请先练另一个词。")
    if not read_confirmed:
        raise HTTPException(422, "请确认录音中跟读了当前单词。")
    data = await uploaded(file)
    created, practice_id = time.time(), str(uuid4())
    enabled = int(bool(preferences(user, book)["enabled"]))
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        pending = db.execute(
            "SELECT COUNT(*) FROM word_practices WHERE owner=? AND status IN ('queued','processing')",
            (user,),
        ).fetchone()[0]
        daily = db.execute(
            "SELECT COUNT(*) FROM word_practices WHERE owner=? AND created>?",
            (user, created - 86400),
        ).fetchone()[0]
        if pending >= 2 or daily >= 100:
            raise HTTPException(429, "请稍后再提交练习。")
        media_type = (file.content_type or "").split(";")[0]
        if media_type not in {
            "audio/wav",
            "audio/x-wav",
            "audio/webm",
            "audio/ogg",
            "audio/mpeg",
            "audio/mp4",
            "audio/flac",
        }:
            media_type = "application/octet-stream"
        audio_path(practice_id).write_bytes(data)
        db.execute(
            "INSERT INTO word_practices VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                practice_id,
                user,
                item["en"],
                book,
                created,
                "queued",
                None,
                None,
                media_type,
                enabled,
            ),
        )
    background.add_task(run_analysis, practice_id, user, data, item["en"], book)
    return {"id": practice_id, "status": "queued"}


class CoachInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=600)


@router.post("/word-practices/{practice_id}/coach")
async def coach(practice_id: str, body: CoachInput, user: str = Depends(owner)):
    row = practice(practice_id, user)
    if row["status"] != "completed":
        raise HTTPException(422, "请先完成这次跟读分析。")
    with database() as db:
        count = db.execute(
            "SELECT COUNT(*) FROM word_coaching WHERE owner=? AND created>?",
            (user, time.time() - 3600),
        ).fetchone()[0]
    if count >= 40:
        raise HTTPException(429, "请稍后再提问。")
    report, trace = await coaching(json.loads(row["result"]), user, body.question, book=row["book"])
    response = {**report, "trace": trace}
    with database() as db:
        # Authorize again after the model request, in case the user deleted this practice.
        exists = db.execute(
            "SELECT 1 FROM word_practices WHERE id=? AND owner=?", (practice_id, user)
        ).fetchone()
        if exists:
            db.execute(
                "INSERT INTO word_coaching VALUES(?,?,?,?,?,?)",
                (
                    str(uuid4()),
                    user,
                    practice_id,
                    time.time(),
                    body.question,
                    json.dumps(response, ensure_ascii=False),
                ),
            )
    return response


@router.post("/word-practices/{practice_id}/resynthesis")
async def resynthesis(
    practice_id: str,
    mode: Literal["pitch", "prosody"] = Form("prosody"),
    user: str = Depends(owner),
):
    row = practice(practice_id, user)
    if row["status"] != "completed" or not audio_path(practice_id).exists():
        raise HTTPException(422, "请先完成可用的跟读分析。")
    try:
        async with httpx.AsyncClient(timeout=60, trust_env=False) as client:
            response = await client.post(
                settings.pronunciation_service_url.rstrip("/") + "/word-resynthesize",
                data={"word": row["word"], "result_json": row["result"], "mode": mode},
                files={
                    "file": (
                        "recording.audio",
                        audio_path(practice_id).read_bytes(),
                        "application/octet-stream",
                    )
                },
            )
            if response.status_code == 422:
                raise HTTPException(
                    422, response.json().get("detail", "这次录音暂不能生成原声韵律示范。")
                )
            response.raise_for_status()
        return Response(
            response.content, media_type="audio/wav", headers={"Cache-Control": "no-store"}
        )
    except httpx.HTTPError as exc:
        raise HTTPException(503, "原声示范暂不可用，请稍后重试。") from exc
