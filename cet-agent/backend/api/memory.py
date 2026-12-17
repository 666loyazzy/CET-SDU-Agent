"""Inspect/dismiss module-scoped memories without changing diagnosis or grades."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from backend.config import settings
from backend.db.models import LearningMemory
from backend.db.session import get_session
from backend.learning_memory import recall
from backend.reading.schemas import ReadingLevel, ReadingType
from backend.writing.schemas import Level

router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("/reading")
async def list_memories(level: ReadingLevel, exercise_type: ReadingType,
                        session: AsyncSession = Depends(get_session)):
    return {"enabled": settings.memory_enabled, "items": await recall(session, level, exercise_type),
            "note": ("仅展示近90天、同级别同题型的有效诊断记忆，最多5条；生成时按需提取。" if settings.memory_enabled
                     else "学习记忆已关闭，已存记录仍可查看或忽略；本次出题不会读取它们。")}


@router.delete("/reading/{memory_id}", status_code=204)
async def dismiss_memory(memory_id: str, session: AsyncSession = Depends(get_session)):
    row = await session.get(LearningMemory, memory_id)
    if row is None or row.user_id != 1 or row.exercise_type not in {
        "banked_cloze", "paragraph_matching", "careful_reading"
    }:
        raise HTTPException(404, "记忆不存在")
    row.dismissed = True
    await session.commit()
    return Response(status_code=204)


@router.get("/diagnosis")
async def list_diagnosis_memories(
    module: Literal["reading", "listening"], level: ReadingLevel, exercise_type: str,
    session: AsyncSession = Depends(get_session),
):
    from backend.diagnosis.memory import recall as recall_diagnosis
    return {"enabled": settings.memory_enabled,
            "items": await recall_diagnosis(session, module, level, exercise_type),
            "note": "近90天可核对原文的补充分析线索，仍待新题验证，不代表能力结论。"}


@router.delete("/diagnosis/{memory_id}", status_code=204)
async def dismiss_diagnosis_memory(memory_id: str, session: AsyncSession = Depends(get_session)):
    row = await session.get(LearningMemory, memory_id)
    if row is None or row.user_id != 1 or row.exercise_type not in {
        "diagnosis_reading", "diagnosis_listening"
    }:
        raise HTTPException(404, "补充诊断记忆不存在")
    row.dismissed = True
    await session.commit()
    return Response(status_code=204)


@router.get("/writing")
async def list_writing_memories(level: Level, session: AsyncSession = Depends(get_session)):
    from backend.writing.memory import recall
    return {"enabled": settings.memory_enabled, "items": await recall(session, level),
            "note": ("近90天同级别作文的待核对评审线索，最多5条；出题或评审后按需整理。" if settings.memory_enabled
                     else "学习记忆已关闭；已存记录仍可查看或忽略，不参与后续生成。")}


@router.delete("/writing/{memory_id}", status_code=204)
async def dismiss_writing_memory(memory_id: str, session: AsyncSession = Depends(get_session)):
    row = await session.get(LearningMemory, memory_id)
    if row is None or row.user_id != 1 or row.exercise_type != "writing":
        raise HTTPException(404, "作文记忆不存在")
    row.dismissed = True
    await session.commit()
    return Response(status_code=204)
