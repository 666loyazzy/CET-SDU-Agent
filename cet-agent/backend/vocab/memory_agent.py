"""Adaptive reinforcement cards for the vocabulary study plan.

The public seam is deliberately small: callers provide one word plus the
learner signal that triggered help, and receive one validated reinforcement
card.  Prompting, JSON repair, strategy selection, and the offline fallback
stay behind that seam so the word-book UI does not depend on an LLM provider.
"""

from __future__ import annotations

import asyncio
import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.agent.llm_client import get_llm_client

MemoryTrigger = Literal["manual", "marked", "forgotten", "repeat_view"]
MemoryStrategy = Literal["association", "context", "contrast", "retrieval"]


class MemoryAgentInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    level: Literal["cet4", "cet6"]
    word: str = Field(pattern=r"^[A-Za-z][A-Za-z'’-]{0,79}$")
    meaning: str = Field(min_length=1, max_length=400)
    example: str = Field(default="", max_length=4000)
    example_translation: str = Field(default="", max_length=4000)
    trigger: MemoryTrigger = "manual"


class MemoryAgentDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy: MemoryStrategy
    strategy_label: str = Field(min_length=2, max_length=24)
    memory_hook_zh: str = Field(min_length=8, max_length=240)
    contrast_word: str = Field(default="", max_length=80)
    contrast_note_zh: str = Field(default="", max_length=240)
    context_en: str = Field(min_length=4, max_length=500)
    context_zh: str = Field(min_length=2, max_length=500)
    cloze_en: str = Field(min_length=4, max_length=500)
    recall_prompt_zh: str = Field(min_length=4, max_length=180)

    @model_validator(mode="after")
    def validate_learning_content(self):
        if self.cloze_en.count("_____") != 1:
            raise ValueError("cloze_en must contain exactly one visible blank marker")
        if bool(self.contrast_word) != bool(self.contrast_note_zh):
            raise ValueError("contrast word and note must be provided together")
        return self


class MemoryAgentCard(MemoryAgentDraft):
    word: str
    meaning: str
    source: Literal["ai", "quick_fallback"]


_STRATEGY_BY_TRIGGER: dict[MemoryTrigger, tuple[MemoryStrategy, str]] = {
    "manual": ("context", "语境联结"),
    "marked": ("contrast", "重点辨析"),
    "forgotten": ("retrieval", "主动回忆"),
    "repeat_view": ("association", "再次编码"),
}


def _extract_json(raw: str) -> dict:
    cleaned = re.sub(
        r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw, flags=re.MULTILINE
    ).strip()
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ValueError("model did not return a JSON object")
        value = json.loads(match.group(0))
    if not isinstance(value, dict):
        raise TypeError("model output must be an object")
    return value


def _replace_word_with_blank(text: str, word: str) -> str:
    compact = " ".join(text.replace("\n", " ").split())
    if compact:
        replaced, count = re.subn(
            rf"(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])",
            "_____",
            compact,
            count=1,
            flags=re.IGNORECASE,
        )
        if (count and len(replaced) <= 500 and replaced.count("_____") == 1
                and not re.search(rf"(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])",
                                  replaced, flags=re.IGNORECASE)):
            return replaced
    return "_____"


def _fallback_context(request: MemoryAgentInput) -> str:
    example = " ".join(request.example.replace("\n", " ").split())
    if len(example) >= 4:
        return example[:500]
    return f"I can use the word {request.word} in a clear English sentence."


def build_quick_memory_card(request: MemoryAgentInput) -> MemoryAgentCard:
    """Return an immediate, honest reinforcement card without an API call."""
    strategy, label = _STRATEGY_BY_TRIGGER[request.trigger]
    context = _fallback_context(request)
    context_zh = (
        " ".join(request.example_translation.replace("\n", " ").split())[:500]
        or f"在完整语境中理解“{request.meaning}”。"
    )
    if len(context_zh) < 2:
        context_zh = f"在完整语境中理解“{request.meaning}”。"
    meaning_hint = request.meaning[:80]
    hook_by_strategy = {
        "association": (
            f"把 {request.word} 与核心意思“{meaning_hint}”重新绑定："
            "先读一遍，再遮住中文，用自己的话回忆一次。"
        ),
        "context": (
            f"先抓住 {request.word} 的核心意思“{meaning_hint}”，"
            "然后回到例句判断它在句子里承担的作用。"
        ),
        "contrast": (
            f"把 {request.word} 单独列为重点词：先确认“{meaning_hint}”，"
            "再看词形并完整拼读，避免只记住模糊印象。"
        ),
        "retrieval": (
            f"不要立刻重复看释义。看到 {request.word} 后先回忆“{meaning_hint}”，"
            "停顿三秒，再用下面的挖空句检查。"
        ),
    }
    return MemoryAgentCard(
        word=request.word.lower().replace("’", "'"),
        meaning=request.meaning.strip(),
        strategy=strategy,
        strategy_label=label,
        memory_hook_zh=hook_by_strategy[strategy][:240],
        contrast_word="",
        contrast_note_zh="",
        context_en=context,
        context_zh=context_zh,
        cloze_en=_replace_word_with_blank(context, request.word),
        recall_prompt_zh="先在心里补全空格，再点击“显示答案”核对。",
        source="quick_fallback",
    )


def _prompt(request: MemoryAgentInput, repair_error: str = "") -> str:
    strategy, label = _STRATEGY_BY_TRIGGER[request.trigger]
    payload = request.model_dump()
    instruction = f"""
Create one compact memory-reinforcement card for a Chinese {request.level.upper()} learner.
The behavioral trigger is {request.trigger}; prefer strategy {strategy} ({label}).
Use the supplied Chinese meaning as ground truth. Keep English natural and level-appropriate.
The memory hook must be practical and truthful. Never invent etymology, word roots,
pronunciation rules, or historical claims. A contrast word is optional; only include it
when it is genuinely confusable, otherwise return empty strings for both contrast fields.
Use the supplied example when it is natural. cloze_en must replace the target word with
the exact marker _____ and must not reveal the answer elsewhere in that field.
Return only JSON with exactly these fields:
strategy, strategy_label, memory_hook_zh, contrast_word, contrast_note_zh,
context_en, context_zh, cloze_en, recall_prompt_zh.
""".strip()
    if repair_error:
        instruction += f"\nRepair the previous result. Validation error: {repair_error}"
    return instruction + "\nInput:\n" + json.dumps(payload, ensure_ascii=False)


async def generate_memory_card(request: MemoryAgentInput) -> MemoryAgentCard:
    """Generate one validated card, falling back locally after two short attempts."""
    try:
        llm = get_llm_client()
    except Exception:  # noqa: BLE001 -- provider configuration failures use the local card
        return build_quick_memory_card(request)

    last_error = ""
    for attempt in range(2):
        chunks: list[str] = []
        try:
            async with asyncio.timeout(8):
                async for chunk in llm.stream(
                    messages=[
                        {
                            "role": "user",
                            "content": _prompt(request, last_error if attempt else ""),
                        }
                    ],
                    system=(
                        "You are a vocabulary memory coach. Produce one concise, "
                        "evidence-conscious reinforcement card in strict JSON."
                    ),
                ):
                    chunks.append(chunk)
            draft = MemoryAgentDraft.model_validate(_extract_json("".join(chunks)))
            if re.search(rf"(?<![A-Za-z]){re.escape(request.word)}(?![A-Za-z])",
                         draft.cloze_en, flags=re.IGNORECASE):
                raise ValueError("cloze_en must not reveal the target word")
            return MemoryAgentCard(
                **draft.model_dump(),
                word=request.word.lower().replace("’", "'"),
                meaning=request.meaning.strip(),
                source="ai",
            )
        except TimeoutError:
            # A memory aid must feel immediate. One slow provider call should
            # fall back locally instead of making the learner wait twice.
            break
        except Exception as exc:  # noqa: BLE001 -- all provider/validation errors share this fallback
            last_error = str(exc)[:300]
    return build_quick_memory_card(request)
