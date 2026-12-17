"""Private, level-specific paper catalogue. A session owns a frozen copy of its paper."""

from __future__ import annotations

import json
import math
import re
import uuid
from pathlib import Path

import av
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.db.models import TimedExamPaper, TimedExamSession
from backend.timed_exam.service import CATEGORY_BREAK_SECONDS, LISTENING_PREP_SECONDS


def audio_dir() -> Path:
    return settings.data_dir / "timed-exam-audio"


def recording_path(recording: dict) -> Path:
    name = recording["file"]
    if not re.fullmatch(r"[a-z0-9_-]+\.mp3", name):
        raise ValueError("无效的录音文件名")
    return audio_dir() / name


def measure_audio(path: Path) -> float:
    with av.open(str(path)) as stream:
        if not stream.streams.audio or not stream.duration or stream.duration <= 0:
            raise ValueError("无法读取听力时长")
        return stream.duration / av.time_base


def paper_title(paper: TimedExamPaper) -> str:
    level = "四级" if paper.level == "cet4" else "六级"
    return f"{paper.exam_year} 年 {paper.exam_month} 月 · {level}第 {paper.set_no} 套"


def unavailable_reason(paper: TimedExamPaper) -> str | None:
    if paper.incomplete_reason:
        return paper.incomplete_reason
    recording = json.loads(paper.content_json)["listening"]["recording"]
    audio = recording_path(recording)
    if not audio.is_file() or audio.stat().st_size != recording["bytes"]:
        return "配套录音需要重新导入"
    return None


async def list_papers(session: AsyncSession, level: str) -> list[dict]:
    rows = await session.scalars(
        select(TimedExamPaper).where(TimedExamPaper.level == level).order_by(
            TimedExamPaper.exam_year.desc(), TimedExamPaper.exam_month.desc(),
            TimedExamPaper.set_no,
        )
    )
    result = []
    for paper in rows:
        reason = unavailable_reason(paper)
        result.append({
            "id": paper.id, "title": paper_title(paper),
            "year": paper.exam_year, "month": paper.exam_month, "set_no": paper.set_no,
            "available": reason is None, "reason": reason,
        })
    return result


async def claim_paper(session: AsyncSession, level: str, paper_id: str) -> TimedExamSession:
    paper = await session.get(TimedExamPaper, paper_id)
    if paper is None or paper.level != level:
        raise HTTPException(404, "当前级别没有这份真题")
    reason = unavailable_reason(paper)
    if reason:
        raise HTTPException(409, reason)
    content = json.loads(paper.content_json)
    content["paper"] = {"id": paper.id, "title": paper_title(paper)}
    exam = TimedExamSession(
        id=uuid.uuid4().hex, user_id=1, level=level, status="ready", phase="ready",
        content_json=json.dumps(content, ensure_ascii=False),
    )
    session.add(exam)
    await session.commit()
    return exam


def recording_schedule(listening: dict) -> tuple[list[dict], int]:
    """One original track contains spoken questions and answer gaps. Don't add them twice."""
    recording = listening["recording"]
    duration = measure_audio(recording_path(recording))
    starts = [0, *recording["section_offsets"]]
    ends = [*starts[1:], duration]
    groups: dict[str, list] = {}
    for passage in listening["passages"]:
        groups.setdefault(passage["section"], []).append(passage)
    if len(starts) != len(groups) or any(b <= a for a, b in zip(starts, ends)):
        raise ValueError("原声与题型分段不匹配")
    schedule = []
    offset = LISTENING_PREP_SECONDS
    for (section, pages), start, end in zip(groups.items(), starts, ends):
        audio_end = offset + (end - start)
        next_offset = audio_end + CATEGORY_BREAK_SECONDS if end < duration else math.ceil(audio_end)
        schedule.append({
            "passage_id": pages[0]["id"], "section": section,
            "section_label": pages[0]["section_label"], "audio_offset": start,
            "audio_start_offset": offset, "audio_end_offset": audio_end,
            "answer_end_offset": audio_end, "category_break_end_offset": next_offset,
            "question_count": sum(len(p["questions"]) for p in pages),
        })
        offset = next_offset
    return schedule, int(offset)
