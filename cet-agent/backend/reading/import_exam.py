"""Import a normalized CET reading export into the local reading tables.

The source PDF supplied for the 2026-06 paper is image-only. We therefore
normalize the verified English text once outside the app and import the
resulting JSON. The importer is deliberately idempotent: an existing
level/year/month/set/type is refreshed from the normalized export so a
corrected source can repair an item without creating duplicates.

Usage::

    python -m backend.reading.import_exam /path/to/reading_2026_06.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select

from backend.db.models import ReadingExercise, ReadingQuestion
from backend.db.session import async_session_factory
from backend.reading.schemas import INSTRUCTIONS


async def import_payload(payload: dict[str, Any]) -> int:
    imported = 0
    async with async_session_factory() as session:
        for item in payload.get("exercises", []):
            identity = (
                ReadingExercise.source == "exam",
                ReadingExercise.level == item["level"],
                ReadingExercise.exam_year == item["exam_year"],
                ReadingExercise.exam_month == item["exam_month"],
                ReadingExercise.set_no == item["set_no"],
                ReadingExercise.exercise_type == item["exercise_type"],
            )
            existing = await session.scalar(select(ReadingExercise).where(*identity))
            if existing is None:
                exercise = ReadingExercise(
                    source="exam",
                    level=item["level"],
                    exercise_type=item["exercise_type"],
                    title=item["title"],
                    instruction=INSTRUCTIONS[item["exercise_type"]],
                    content_json=json.dumps(item["content"], ensure_ascii=False),
                    exam_year=item["exam_year"],
                    exam_month=item["exam_month"],
                    set_no=item["set_no"],
                    is_original=False,
                    model_name=None,
                )
                session.add(exercise)
                await session.flush()
                imported += 1
            else:
                exercise = existing
                exercise.title = item["title"]
                exercise.instruction = INSTRUCTIONS[item["exercise_type"]]
                exercise.content_json = json.dumps(item["content"], ensure_ascii=False)
                await session.execute(
                    delete(ReadingQuestion).where(ReadingQuestion.exercise_id == exercise.id)
                )
            for question in item["questions"]:
                session.add(
                    ReadingQuestion(
                        exercise_id=exercise.id,
                        q_no=question["q_no"],
                        passage_index=question.get("passage_index", 1),
                        stem=question["stem"],
                        options_json=(
                            json.dumps(question["options"], ensure_ascii=False)
                            if question.get("options") is not None
                            else None
                        ),
                        answer=question["answer"],
                        explanation_zh=question.get(
                            "explanation_zh", "正确选项对应原文中的关键信息。"
                        ),
                        evidence=question.get("evidence", ""),
                        ability_tags_json=json.dumps(
                            question.get("ability_tags", []), ensure_ascii=False
                        ),
                    )
                )
        await session.commit()
    return imported


async def main(path: Path) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    print(f"imported {await import_payload(payload)} reading exercises")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("json_path", type=Path)
    args = parser.parse_args()
    asyncio.run(main(args.json_path))
