"""Build on-demand timed sessions from verified December 2025 local papers."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.db.models import ListeningPassage, ListeningQuestion, ReadingExercise, TimedExamSession
from backend.timed_exam.service import SECTION_LABELS, _exercise_snapshot, serialize_exam


def directory() -> Path:
    return settings.data_dir / "past-papers" / "2025-12"


def available(level: str) -> dict[int, dict]:
    try:
        rows = json.loads((directory() / "index.json").read_text(encoding="utf-8"))
        return {p["set_no"]: p for p in rows
                if p["level"] == level and p["set_no"] in (1, 2)
                and len(p["reading_ids"]) == 3
                and len(p["listening_ids"]) == (7 if level == "cet6" else 8)
                and all((directory() / f"{int(pid)}.mp3").is_file() for pid in p["listening_ids"])}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


async def create_local(session: AsyncSession, level: str, number: int) -> dict:
    paper = available(level).get(number)
    if paper is None:
        raise HTTPException(404, "本地试卷或听力文件不完整，请检查题库。")
    def matches(row):
        return row and (row.level, row.exam_year, row.exam_month, row.set_no) == (level, 2025, 12, number)

    invalid = HTTPException(409, "本地试卷与题库不一致，请核对导入数据。")
    reading = []
    for rid in paper["reading_ids"]:
        row = await session.get(ReadingExercise, rid)
        if not matches(row) or row.source != "exam" or row.pool_hidden:
            raise invalid
        reading.append(await _exercise_snapshot(session, row))
    exam_id = uuid.uuid4().hex
    listening = []
    for pid in paper["listening_ids"]:
        part = await session.get(ListeningPassage, pid)
        if not matches(part):
            raise invalid
        qs = (await session.scalars(select(ListeningQuestion)
              .where(ListeningQuestion.passage_id == pid).order_by(ListeningQuestion.q_no))).all()
        listening.append(dict(id=pid, source="exam", section=part.section,
            section_label=SECTION_LABELS[part.section], index_in_section=part.index_in_section,
            audio_url=f"/api/timed-exams/{exam_id}/audio/{pid}",
            questions=[dict(id=f"l-{pid}-{q.q_no}", q_no=q.q_no, stem=q.stem,
                            options=json.loads(q.options_json), answer=q.answer) for q in qs]))
    for parts, expected in [(listening, range(1, 26)), (reading, range(26, 56))]:
        questions = [q for section in parts for q in section["questions"]]
        if [q["q_no"] for q in questions] != list(expected) or any(not q["answer"] for q in questions):
            raise invalid
    content = dict(local_set=number, writing={"prompt": paper["writing"]},
        translation={"instruction": "Translate the following passage into English.", "prompt": paper["translation"]},
        reading={"sections": reading}, listening={"passages": listening})
    exam = TimedExamSession(id=exam_id, user_id=1, level=level, status="ready", phase="ready",
        content_json=json.dumps(content, ensure_ascii=False),
        response_json=json.dumps(dict(writing="", listening={}, reading={}, translation="")))
    session.add(exam)
    await session.commit()
    await session.refresh(exam)
    return serialize_exam(exam)

