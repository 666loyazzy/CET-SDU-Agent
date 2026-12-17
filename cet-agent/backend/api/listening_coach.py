"""Persisted, optional coaching for the first wrong question of an attempt."""
import asyncio
import json
import re
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Literal

from backend.db.models import ListeningAttempt, ListeningCoach
from backend.db.session import get_session
from backend.listening.coach import LABELS, generate_training, public_attempt

router = APIRouter(prefix="/listening/attempts", tags=["listening-coach"])

async def load(session, attempt_id):
    row = await session.get(ListeningCoach, attempt_id)
    if row is None:
        raise HTTPException(404, "该次练习没有待诊断错题")
    return row, json.loads(row.data_json)

def public_state(row, data):
    stage = data["stage"]
    cause = data.get("cause")
    label, observation = LABELS.get(cause, ("", ""))
    question = {k: v for k, v in data["question"].items() if k != "answer"}
    output = {
        "attempt_id": row.attempt_id, "version": row.version, "stage": stage,
        "question": question, "cause": cause, "label": label, "observation": observation,
        "revealed": data["revealed"], "trace": data.get("trace", []),
        "unknown_words": data.get("unknown_words", []),
        "transcript": data["transcript"] if stage == "text_retry" else None,
        "audio_url": data["audio_url"], "audio_start": data.get("audio_start"),
        "audio_end": data.get("audio_end"), "focus": data.get("pack", {}).get("focus"),
        "training_result": data.get("training_result"),
        "transfer_result": data.get("transfer_result"),
        "task": None,
    }
    if stage in ("training", "transfer", "done"):
        task_key = "training" if stage == "training" else "transfer"
        task = data["pack"][task_key]
        output["task"] = {k: task[k] for k in ("transcript", "stem", "options")}
        output["task"]["display_text"] = stage == "training" and cause in ("vocabulary", "comprehension")
    return output

async def save(session, row, data):
    # Compare-and-swap: two browser tabs cannot overwrite each other's steps.
    version = row.version
    result = await session.execute(
        update(ListeningCoach).where(
            ListeningCoach.attempt_id == row.attempt_id, ListeningCoach.version == version
        ).values(data_json=json.dumps(data, ensure_ascii=False), version=version + 1),
        execution_options={"synchronize_session": False},
    )
    if result.rowcount != 1:
        await session.rollback()
        raise HTTPException(409, "练习状态已更新，请刷新后继续")
    await session.commit()
    await session.refresh(row)
    return public_state(row, data)

@router.get("/{attempt_id}/coach")
async def get_coach(attempt_id: str, session: AsyncSession = Depends(get_session)):
    row, data = await load(session, attempt_id)
    return public_state(row, data)

@router.post("/{attempt_id}/reveal")
async def reveal(attempt_id: str, session: AsyncSession = Depends(get_session)):
    attempt = await session.get(ListeningAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(404, "作答记录不存在")
    row = await session.get(ListeningCoach, attempt_id)
    if row:
        data = json.loads(row.data_json)
        if not data["revealed"]:
            data["revealed"] = True
            if data["stage"] in ("offered", "audio_retry", "text_retry"):
                data.update(stage="completed", cause="skipped")
                data["trace"].append({"action": "skip", "outcome": "直接查看解析"})
            await save(session, row, data)
    return await public_attempt(session, attempt)

class StepRequest(BaseModel):
    version: int = Field(ge=0)
    action: Literal["start", "answer_audio", "answer_text", "training_answer", "transfer_answer"]
    answer: Literal["A", "B", "C", "D"] | None = None
    unknown_words: list[str] = Field(default_factory=list, max_length=20)
    audio_played: bool = False
    script_viewed: bool = False
    play_count: int = Field(default=0, ge=0, le=10000)

@router.post("/{attempt_id}/coach/step")
async def step(attempt_id: str, req: StepRequest, session: AsyncSession = Depends(get_session)):
    row, data = await load(session, attempt_id)
    if req.version != row.version:
        raise HTTPException(409, "步骤已更新，请刷新继续")
    expected = {"offered": "start", "audio_retry": "answer_audio", "text_retry": "answer_text",
                "training": "training_answer", "transfer": "transfer_answer"}.get(data["stage"])
    if expected != req.action:
        raise HTTPException(409, "请按当前步骤完成练习")
    if req.action == "start":
        if data["revealed"]:
            raise HTTPException(409, "已看过答案，不能再做本次诊断")
        data["stage"] = "audio_retry"
    elif req.action in ("answer_audio", "answer_text"):
        if data["revealed"] or req.answer is None:
            raise HTTPException(422, "请先选择答案")
        if req.action == "answer_audio" and not req.audio_played:
            raise HTTPException(422, "请先重听录音，或跳过诊断")
        correct = req.answer == data["question"]["answer"]
        data["trace"].append({
            "action": req.action, "answer": req.answer,
            "correct": correct, "at": datetime.now(UTC).isoformat(),
            "condition": "audio_replay" if req.action == "answer_audio" else "transcript_assisted",
            "outcome": ("重听后" if req.action == "answer_audio" else "看原文后") + ("答对" if correct else "仍未答对"),
        })
        if req.action == "answer_audio":
            data["stage"] = "completed" if correct else "text_retry"
            if correct:
                data["cause"] = "replay_helped"
        else:
            corpus = {w.lower() for w in re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", data["transcript"])}
            unknown = list(dict.fromkeys(w.strip().lower() for w in req.unknown_words if w.strip()))
            if any(w not in corpus for w in unknown):
                raise HTTPException(422, "生词请填写原文中的英文单词")
            data["unknown_words"] = unknown
            data["trace"][-1]["reported_unknown_words"] = unknown
            data["cause"] = "vocabulary" if unknown else "audio_text_gap" if correct else "comprehension"
            data["stage"] = "completed"
    else:
        if req.answer is None:
            raise HTTPException(422, "请选择答案")
        key = "training" if req.action == "training_answer" else "transfer"
        task = data["pack"][key]
        if not req.audio_played and not req.script_viewed and (key == "transfer" or data["cause"] not in ("vocabulary", "comprehension")):
            raise HTTPException(422, "请先播放练习音频")
        data[key + "_result"] = {
            "answer": task["answer"], "user_answer": req.answer,
            "is_correct": req.answer == task["answer"], "explanation": task["explanation"],
            "evidence": task["evidence"], "transcript": task["transcript"],
            "script_viewed": req.script_viewed, "play_count": req.play_count,
            "completed_at": datetime.now(UTC).isoformat(),
        }
        data["stage"] = "transfer" if key == "training" else "done"
    return await save(session, row, data)

class TrainingRequest(BaseModel):
    version: int = Field(ge=0)

@router.post("/{attempt_id}/coach/training")
async def training(attempt_id: str, req: TrainingRequest, session: AsyncSession = Depends(get_session)):
    row, data = await load(session, attempt_id)
    if data.get("pack"):
        return public_state(row, data)
    if row.version != req.version or data["stage"] != "completed" or not data["revealed"]:
        raise HTTPException(409, "请先完成或跳过诊断并查看解析")
    try:
        async with asyncio.timeout(90):
            data["pack"] = await generate_training(data, data["level"])
    except Exception as exc:
        raise HTTPException(502, "练习生成失败，请稍后重试；本次作答和诊断已保存") from exc
    data["stage"] = "training"
    return await save(session, row, data)
