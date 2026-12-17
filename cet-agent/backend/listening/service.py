"""Shared persistence pipeline for AI-generated listening material.

Both foreground requests and the background candidate pool use this module so
they produce the same database shape, TTS files, and structured analysis.
"""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import GeneratedListeningPassage, GeneratedListeningQuestion
from backend.listening.analyze import generate_analysis
from backend.listening.generate import generate_passage
from backend.listening.tts import synthesize_passage_audio

log = logging.getLogger("cet-agent.listening.service")


async def next_visible_index(session: AsyncSession, level: str, section: str) -> int:
    """Return the next user-visible index, excluding hidden pool candidates."""
    current = await session.scalar(
        select(func.max(GeneratedListeningPassage.index_in_section)).where(
            GeneratedListeningPassage.level == level,
            GeneratedListeningPassage.section == section,
            GeneratedListeningPassage.pool_hidden.is_(False),
        )
    )
    return int(current or 0) + 1


class PassageAudioError(RuntimeError):
    """Audio provider failed after the generated passage was stored."""


async def persist_generated_passage(
    session: AsyncSession,
    *,
    level: str,
    scene_hint: str | None,
    payload: dict[str, Any],
    pool_hidden: bool = False,
    with_analysis: bool = True,
) -> tuple[GeneratedListeningPassage, list[GeneratedListeningQuestion]]:
    """Persist a validated LLM payload, then generate audio and analysis.

    TTS and analysis retain the existing best-effort behavior: either may fail
    without discarding an otherwise valid exercise. Hidden pool items use index
    0 until claimed so they do not create gaps in the visible item numbering.
    """
    passage = GeneratedListeningPassage(
        level=level,
        section=payload["section"],
        index_in_section=(
            0
            if pool_hidden
            else await next_visible_index(session, level, payload["section"])
        ),
        transcript=payload["transcript"],
        speakers=payload["speakers"],
        tags_json=(
            json.dumps(payload["tags"], ensure_ascii=False)
            if payload["tags"]
            else None
        ),
        scene_hint=scene_hint,
        model_name=payload["model_name"],
        pool_hidden=pool_hidden,
    )
    session.add(passage)
    await session.flush()

    questions: list[GeneratedListeningQuestion] = []
    for question in payload["questions"]:
        row = GeneratedListeningQuestion(
            passage_id=passage.id,
            q_no=question["q_no"],
            stem=question["stem"],
            options_json=json.dumps(question["options"], ensure_ascii=False),
            answer=question["answer"],
        )
        session.add(row)
        questions.append(row)
    await session.commit()
    await session.refresh(passage)

    tts_input = {
        "id": passage.id,
        "level": passage.level,
        "speakers": passage.speakers,
        "transcript": passage.transcript,
        "questions": [
            {
                "q_no": question.q_no,
                "stem": question.stem,
                "options": json.loads(question.options_json),
            }
            for question in questions
        ],
    }
    analysis_input = {
        "id": passage.id,
        "level": passage.level,
        "section": passage.section,
        "speakers": passage.speakers,
        "transcript": passage.transcript,
        "questions": [
            {
                "q_no": question.q_no,
                "stem": question.stem,
                "options": json.loads(question.options_json),
                "answer": question.answer,
            }
            for question in questions
        ],
    }
    if with_analysis:
        tts_result, analysis_result = await asyncio.gather(
            synthesize_passage_audio(tts_input),
            generate_analysis(analysis_input),
            return_exceptions=True,
        )
    else:
        try:
            tts_result = await synthesize_passage_audio(tts_input)
        except Exception as exc:
            raise PassageAudioError("无法合成听力音频") from exc
        analysis_result = None
    if isinstance(tts_result, Exception):
        log.warning("TTS synthesis failed for passage %d: %s", passage.id, tts_result)
    else:
        passage.audio_path = str(tts_result)
        manifest_path = Path(tts_result).with_name(f"{passage.id}_segments.json")
        if manifest_path.exists():
            passage.audio_segments_json = manifest_path.read_text(encoding="utf-8")

    if isinstance(analysis_result, Exception):
        log.warning("analysis generation failed for passage %d: %s", passage.id, analysis_result)
    elif analysis_result is not None:
        passage.analysis_json = json.dumps(analysis_result, ensure_ascii=False)

    await session.commit()
    await session.refresh(passage)
    return passage, questions


async def build_generated_passage(
    session: AsyncSession,
    *,
    level: str,
    section: str,
    topic_tag: str | None = None,
    scene_hint: str | None = None,
    pool_hidden: bool = False,
    question_count: int | None = None,
    with_analysis: bool = True,
) -> tuple[GeneratedListeningPassage, list[GeneratedListeningQuestion]]:
    """Generate and fully materialize one listening exercise."""
    payload = await generate_passage(
        level=level,
        section=section,
        topic_tag=topic_tag,
        scene_hint=scene_hint,
        question_count=question_count,
    )
    return await persist_generated_passage(
        session,
        level=level,
        scene_hint=scene_hint,
        payload=payload,
        pool_hidden=pool_hidden,
        with_analysis=with_analysis,
    )
