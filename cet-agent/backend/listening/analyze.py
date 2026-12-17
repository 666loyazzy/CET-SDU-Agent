"""Generate structured per-question analysis for an AI-generated listening passage.

Design mirrors `generate.py`:
- Non-streaming main-chat LLM call (settings.openai_* — matches passage generation)
- Strict JSON output enforced via prompt + robust parser (markdown fence strip → json.loads → regex fallback → schema check)
- One retry on malformed output

Output shape (per Q):
    {"q_no": int, "correct_reason": str, "distractors": {"A|B|C|D": str, ...},
     "evidence": str  # a complete sentence copied verbatim from transcript}

`evidence` is guaranteed by prompt to be a substring of the transcript so the
frontend can find + highlight it with a plain string search.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from openai import AsyncOpenAI

from backend.agent.text_client import text_client

from backend.agent.openai_compat import chat_completion_controls
from backend.config import settings

log = logging.getLogger("cet-agent.listening.analyze")

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.MULTILINE)
_OBJ_RE = re.compile(r"\{.*\}", re.DOTALL)


def _extract_json(raw: str) -> dict[str, Any] | None:
    text = _FENCE_RE.sub("", raw).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = _OBJ_RE.search(text)
        if not m:
            return None
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            return None


def _build_user_prompt(passage: dict[str, Any]) -> str:
    """Emit the whole passage + questions as context for the analysis LLM."""
    lines = [
        "Given the CET listening passage and its multiple-choice questions below, "
        "produce a structured JSON analysis for each question.\n",
        f"Level: {passage['level'].upper()}",
        f"Section: {passage['section']}",
        f"Speakers: {passage['speakers']}",
        "",
        "TRANSCRIPT:",
        passage["transcript"],
        "",
        "QUESTIONS:",
    ]
    for q in passage["questions"]:
        opts = q["options"]
        lines.append(
            f"Q{q['q_no']}: {q['stem']}\n"
            f"  A. {opts['A']}\n"
            f"  B. {opts['B']}\n"
            f"  C. {opts['C']}\n"
            f"  D. {opts['D']}\n"
            f"  Correct answer: {q['answer']}"
        )
    lines.append("")
    lines.append(
        'Output ONLY this JSON, no markdown, no prose:\n'
        '{"questions":[\n'
        '  {"q_no":1,\n'
        '   "correct_reason":"why the correct answer is right, 1-2 sentences, in Chinese",\n'
        '   "distractors":{"A":"why A is wrong (skip if A is correct)","B":"...","C":"...","D":"..."},\n'
        '   "evidence":"one complete sentence copied verbatim from the transcript that supports the correct answer"\n'
        '  },\n'
        '  ...\n'
        ']}\n'
        "STRICT RULES:\n"
        "- `evidence` MUST be an exact substring of the transcript above (the frontend does a "
        "  substring search for it). Do not paraphrase or change casing/punctuation.\n"
        "- `distractors` keys are only for WRONG options. Skip the letter of the correct answer.\n"
        "- All reasoning goes in Chinese (学生看的). Only the `evidence` field stays English.\n"
        "- One entry per question, in order. Never merge questions."
    )
    return "\n".join(lines)


def _validate(obj: dict[str, Any], expected_q_nos: list[int], transcript: str) -> list[dict[str, Any]]:
    if not isinstance(obj, dict):
        raise ValueError("top-level not an object")
    items = obj.get("questions")
    if not isinstance(items, list) or len(items) != len(expected_q_nos):
        raise ValueError(f"questions must be a list of {len(expected_q_nos)}, got {items}")

    out: list[dict[str, Any]] = []
    for i, entry in enumerate(items):
        expected_no = expected_q_nos[i]
        if not isinstance(entry, dict):
            raise ValueError(f"entry {i}: not an object")
        q_no = entry.get("q_no")
        if q_no != expected_no:
            # Not fatal — coerce back to the expected order rather than raise
            log.warning("analysis: entry %d q_no=%r expected %d — overriding", i, q_no, expected_no)
        correct_reason = entry.get("correct_reason")
        if not isinstance(correct_reason, str) or not correct_reason.strip():
            raise ValueError(f"entry {i}: correct_reason missing")
        distractors_raw = entry.get("distractors") or {}
        if not isinstance(distractors_raw, dict):
            raise ValueError(f"entry {i}: distractors must be an object")
        distractors: dict[str, str] = {}
        for k, v in distractors_raw.items():
            if k in ("A", "B", "C", "D") and isinstance(v, str) and v.strip():
                distractors[k] = v.strip()
        evidence = entry.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError(f"entry {i}: evidence missing")
        # Soft check: warn if evidence isn't a substring, but don't fail — some
        # LLM slop will paraphrase. Frontend just won't highlight if match fails.
        if evidence.strip() not in transcript:
            log.warning("analysis: entry %d evidence not found in transcript verbatim: %r",
                        i, evidence[:80])
        out.append({
            "q_no": expected_no,
            "correct_reason": correct_reason.strip(),
            "distractors": distractors,
            "evidence": evidence.strip(),
        })
    return out


async def generate_analysis(passage: dict[str, Any]) -> list[dict[str, Any]]:
    """Return a list of per-question analysis dicts. Raises ValueError on
    unrecoverable malformed output after one retry."""
    if not passage.get("questions"):
        raise ValueError("passage has no questions to analyze")

    expected_q_nos = [q["q_no"] for q in passage["questions"]]
    transcript = passage["transcript"]

    route = settings.text_model()
    if not route.api_key:
        raise ValueError("听力分析模型不可用，请检查模型设置。")
    client = text_client(route, AsyncOpenAI)
    model = route.model
    system = (
        "You are a senior CET listening exam analyst. You explain multiple-choice "
        "listening questions to Chinese students: why the correct answer is right, "
        "why each distractor is wrong, and which transcript sentence proves it."
    )
    user = _build_user_prompt(passage)

    last_err: Exception | None = None
    last_raw = ""
    for attempt in (1, 2):
        try:
            resp = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                **chat_completion_controls(
                    model=model,
                    base_url=route.base_url,
                    max_tokens=2500,
                    temperature=0.4,
                    json_mode=True,
                ),
            )
        except Exception as e:
            if getattr(e, "status_code", None) in (400, 401, 402, 403, 404):
                raise
            log.exception("analysis LLM call failed on attempt %d", attempt)
            last_err = e
            continue
        msg = resp.choices[0].message
        raw = getattr(msg, "content", None) or ""
        last_raw = raw
        obj = _extract_json(raw)
        if obj is None:
            log.warning("analysis attempt %d: JSON not extractable; raw head: %r", attempt, raw[:200])
            user = user + "\n\nPrevious attempt failed: response was not valid JSON. Output ONLY the JSON."
            continue
        try:
            return _validate(obj, expected_q_nos, transcript)
        except ValueError as e:
            log.warning("analysis attempt %d: validation failed: %s", attempt, e)
            last_err = e
            user = user + f"\n\nPrevious attempt failed validation: {e}. Fix and re-output ONLY the JSON."
            continue

    raise ValueError(
        f"analysis generation failed after 2 attempts: {last_err!r}; last raw={last_raw[:400]!r}"
    )


# --- Tutor chat: streaming follow-up on top of the analysis ---

from collections.abc import AsyncIterator  # noqa: E402


def _build_tutor_system_prompt(
    passage: dict[str, Any],
    analysis: list[dict[str, Any]] | None,
) -> str:
    parts = [
        "You are a warm and patient CET listening tutor. A Chinese student has just done "
        "the passage below and is asking you follow-up questions. Answer in Chinese by "
        "default (the user is Chinese); include short English quotes when referring to "
        "specific transcript wording. Keep replies focused, 2-4 sentences unless the "
        "student explicitly asks for more depth. Never invent transcript content — only "
        "cite what actually appears below.",
        "",
        f"LEVEL: {passage['level'].upper()}",
        f"SECTION: {passage['section']}",
        "",
        "TRANSCRIPT:",
        passage["transcript"],
        "",
        "QUESTIONS:",
    ]
    for q in passage["questions"]:
        opts = q["options"]
        parts.append(
            f"Q{q['q_no']}: {q['stem']}\n"
            f"  A. {opts['A']}\n"
            f"  B. {opts['B']}\n"
            f"  C. {opts['C']}\n"
            f"  D. {opts['D']}\n"
            f"  Correct: {q['answer']}"
        )
    if analysis:
        parts.append("")
        parts.append("PRE-COMPUTED ANALYSIS (may reuse):")
        for entry in analysis:
            parts.append(
                f"Q{entry['q_no']} correct_reason: {entry['correct_reason']}\n"
                f"  distractors: {entry.get('distractors') or {}}\n"
                f"  evidence: {entry.get('evidence','')}"
            )
    return "\n".join(parts)


async def stream_tutor_chat(
    passage: dict[str, Any],
    analysis: list[dict[str, Any]] | None,
    history: list[dict[str, str]],
    user_message: str,
) -> AsyncIterator[dict]:
    """Yield SSE-shaped dicts: {type: text|done|error, ...}.

    Uses the main text route, with a complete legacy speaking route if needed.
    """
    route = settings.text_model("speaking")
    api_key, base_url, model = route.api_key, route.base_url, route.model
    if not api_key:
        yield {"type": "error", "message": "LLM API key not configured"}
        return

    system = _build_tutor_system_prompt(passage, analysis)
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for h in history:
        role = h.get("role")
        content = h.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_message})

    kwargs: dict = {
        "model": model,
        "messages": messages,
        "stream": True,
        **chat_completion_controls(
            model=model,
            base_url=base_url,
            max_tokens=500,
            temperature=0.4,
        ),
    }
    client = text_client(route, AsyncOpenAI)
    try:
        stream = await client.chat.completions.create(**kwargs)
    except Exception:  # noqa: BLE001
        log.exception("tutor chat stream start failed")
        yield {"type": "error", "message": "分析服务暂时不可用，请检查模型配置。"}
        return

    text_emitted = False
    try:
        async for chunk in stream:
            choices = getattr(chunk, "choices", None) or []
            if not choices:
                continue
            delta_obj = getattr(choices[0], "delta", None)
            delta = getattr(delta_obj, "content", None) or ""
            if not delta:
                continue
            yield {"type": "text", "delta": delta}
            if delta.strip():
                text_emitted = True
    except Exception:  # noqa: BLE001
        log.exception("tutor chat stream chunk failed")
        yield {"type": "error", "message": "分析中断，请稍后重试。"}
        return

    if not text_emitted:
        yield {"type": "text", "delta": "抱歉, 我没能给出回复, 麻烦再问一次~"}
    yield {"type": "done"}
