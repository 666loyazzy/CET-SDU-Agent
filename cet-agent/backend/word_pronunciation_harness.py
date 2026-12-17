"""Word analysis ordering, bounded model advice and consent-only memory projections."""

from __future__ import annotations

import copy
import hashlib
import json
import math
import time
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

VERSION = "word-harness-1.1"
ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("english-word-assessment", "english-word-coach", "english-word-memory")
STAGES = (
    "word.validate",
    "audio.decode",
    "audio.quality",
    "reference.decode",
    "reference.quality",
    "praat.extract",
    "text.align",
    "word.compare",
    "word.score",
    "chart.validate",
)


def load_skills(project_root: Path | None = None):
    root = Path(project_root) if project_root is not None else ROOT
    texts, versions = [], {}
    for name in SKILLS:
        text = (root / "skill" / name / "SKILL.md").read_text(encoding="utf-8")
        if not text.startswith("---") or "evidence_ids" not in text:
            raise ValueError(f"Invalid word skill: {name}")
        texts.append(text)
        versions[name] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    digest = hashlib.sha256(json.dumps(versions, sort_keys=True).encode()).hexdigest()
    instruction = (
        "\n\n".join(texts)
        + "\nJSON schema:\n"
        + json.dumps(Advice.model_json_schema(), ensure_ascii=False)
    )
    instruction += "\ncoaching_options:\n" + json.dumps(COACHING_OPTIONS, ensure_ascii=False)
    return instruction, digest, versions


class WordAnalysisHarness:
    """No storage side effects. Failed executions cannot resume or run later stages."""

    def __init__(self, on_trace=None, *, stages=STAGES, skill="english-word-assessment"):
        _, self.skill_digest, versions = load_skills()
        self.skill_versions = versions
        self.skill_version = versions[skill]
        self.stages = tuple(stages)
        self.trace: list[dict] = []
        self.on_trace = on_trace
        self.active = None
        self.failed = False

    def _publish(self):
        if self.on_trace is not None:
            self.on_trace(copy.deepcopy(self.trace))

    def begin(self, stage: str):
        if (
            self.failed
            or self.active is not None
            or len(self.trace) >= len(self.stages)
            or self.stages[len(self.trace)] != stage
        ):
            raise RuntimeError("Word harness stage order violation")
        skill_version = (
            self.skill_versions["english-word-memory"]
            if stage.startswith("memory.")
            else (
                self.skill_versions["english-word-coach"]
                if stage.startswith("coach.")
                else self.skill_version
            )
        )
        self.active = {
            "id": stage,
            "status": "running",
            "started_at": time.time(),
            "skill_version": skill_version,
            "harness_version": VERSION,
        }
        self.trace.append(self.active)
        self._publish()

    def end(self, message="", status="completed"):
        if self.active is None or status not in {"completed", "warning", "skipped"}:
            raise RuntimeError("No active word stage or invalid outcome")
        self.active.update(status=status, finished_at=time.time(), message=message)
        self.active = None
        self._publish()

    def fail(self, reason: str):
        if self.active is None:
            raise RuntimeError("No active word stage")
        self.active.update(status="failed", finished_at=time.time(), message=reason)
        self.active = None
        self.failed = True
        self._publish()

    def run(self, stage: str, operation: Callable):
        self.begin(stage)
        try:
            result = operation()
        except Exception as exc:
            self.fail(str(exc))
            raise
        self.end()
        return result

    def skip(self, stage: str, reason: str):
        self.begin(stage)
        self.end(reason, "skipped")

    def complete(self):
        if self.failed or self.active is not None or len(self.trace) != len(self.stages):
            raise RuntimeError("Incomplete word harness")


# Bounded choices make unsupported factual prose impossible to smuggle through a regex.
COACHING_OPTIONS = {
    "consolidation": {
        "summary": "本次各项已测表现接近示范，继续巩固自然跟读。",
        "steps": [
            "保持当前节奏，自然读完整单词。",
            "先独立跟读，再播放示范对照。",
            "稍后复练，检查发挥是否稳定。",
        ],
    },
    "general": {
        "summary": "先听示范，再完整跟读当前单词。",
        "steps": ["听完整示范。", "用舒适音量读出整个单词。", "回听录音，再录一次。"],
    },
    "recording_quality": {
        "summary": "先调整录音，再练习当前单词。",
        "steps": [
            "回听录音，检查是否清晰。",
            "调整麦克风距离和输入音量。",
            "在安静环境中重新跟读。",
        ],
    },
    "reference": {
        "summary": "先准备当前单词的示范音频。",
        "steps": ["重新播放当前单词示范。", "待示范音频可用后重新跟读。"],
    },
    "alignment": {
        "summary": "请完整跟读当前单词，再对照录音。",
        "steps": ["听完整示范。", "确认所选单词，连续读完后停止录音。", "回听并重新录制完整单词。"],
    },
    "duration": {
        "summary": "这次先对照整个单词的时长。",
        "steps": [
            "交替播放示范和录音，比较整体节奏。",
            "跟随示范节奏读完整单词。",
            "保持录音条件，再录一次。",
        ],
    },
    "syllable_timing": {
        "summary": "这次先练习音节之间的节奏。",
        "steps": [
            "慢速听示范中的音节衔接。",
            "按示范节奏连读各个音节。",
            "恢复自然语速读完整单词。",
        ],
    },
    "relative_energy": {
        "summary": "这次先对照音节的轻重分配。",
        "steps": [
            "交替回听各个音节。",
            "模仿示范的轻重变化，保持舒适音量。",
            "把音节连回整个单词。",
        ],
    },
    "pitch_contour": {
        "summary": "这次先对照单词内的音高走势。",
        "steps": ["听示范中的音高变化。", "在舒适音域内模仿走势。", "自然连读整个单词后回听。"],
    },
    "acoustic_similarity": {
        "summary": "这次先对照录音与示范的声音轮廓。",
        "steps": [
            "确认当前单词并听完整示范。",
            "交替播放示范和录音。",
            "放慢跟读，再恢复自然语速。",
        ],
    },
    "phoneme_segment": {
        "summary": "先回听标记片段，再连回整个单词。",
        "steps": [
            "交替播放标记片段和对应示范。",
            "放慢模仿这一段的声音与衔接。",
            "把片段连回整个单词后重录。",
        ],
    },
}


class Advice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    summary: str = Field(min_length=1, max_length=320)
    evidence_ids: list[str] = Field(max_length=4)
    steps: list[str] = Field(min_length=2, max_length=4)
    focus: str = Field(min_length=1, max_length=40)


def consolidation_finding(result: dict) -> dict | None:
    """Derive positive evidence from usable measurements, never a model verdict."""
    score = result.get("score", {})
    components = score.get("components", [])

    def in_range(value, minimum):
        return type(value) in (int, float) and math.isfinite(value) and minimum <= value <= 100

    if (
        score.get("status") != "scored"
        or not in_range(score.get("total"), 90)
        or not components
        or any(not in_range(c.get("value"), 85) for c in components)
        or not {"duration", "acoustic_similarity"}.issubset(c.get("code") for c in components)
        or result.get("quality", {}).get("usable") is False
        or result.get("quality", {}).get("content_status") == "mismatch_concern"
        or result.get("alignment", {}).get("status") in {"unavailable", "blocked"}
        or any(
            f.get("code") in {"recording_quality", "reference", "alignment", "phoneme_segment"}
            or f.get("id", "").startswith("gate:")
            for f in result.get("findings", [])
        )
        or any(p.get("status") == "adjust" for p in result.get("phonemes", []))
    ):
        return None
    detail = "、".join(f"{c['label']} {c['value']:.1f}" for c in components)
    selection = result.get("selection", {})
    return {
        "id": "word:consolidation",
        "code": "consolidation",
        "label": "巩固练习",
        "evidence": f"本次已测维度：{detail}；单词跟读分 {score['total']:.1f}。",
        "action": COACHING_OPTIONS["consolidation"]["steps"][0],
        "start_s": selection.get("start_s"),
        "end_s": selection.get("end_s"),
        "priority": 0,
    }


def evidence_facts(result: dict) -> list[dict]:
    findings = [f for f in result.get("findings", []) if f.get("code") != "consolidation"]
    positive = consolidation_finding(result)
    if positive is not None:
        findings.append(positive)
    return [
        {
            "id": f["id"],
            "code": f["code"],
            "text": f["evidence"],
            "start_s": f.get("start_s"),
            "end_s": f.get("end_s"),
            "priority": f.get("priority", 0),
            "action": f.get("action", ""),
        }
        for f in findings
    ]


def _focus(result):
    facts = evidence_facts(result)
    for code in ("recording_quality", "reference", "alignment"):
        if any(f["code"] == code for f in facts):
            return code
    if any(f["code"] == "consolidation" for f in facts):
        return "consolidation"
    return max(facts, key=lambda f: f["priority"])["code"] if facts else "general"


def validate_advice(raw: str, evidence: dict) -> Advice:
    if not isinstance(raw, str) or len(raw) > 10000:
        raise ValueError("Invalid word advice response")

    # Reject duplicate keys as well as extra fields, rather than silently accepting the last.
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("Duplicate advice key")
            obj[key] = value
        return obj

    report = Advice.model_validate(json.loads(raw, object_pairs_hook=unique))
    facts = {f["id"]: f for f in evidence_facts(evidence)}
    if len(set(report.evidence_ids)) != len(report.evidence_ids) or any(
        key not in facts for key in report.evidence_ids
    ):
        raise ValueError("Unknown or duplicate word evidence")
    codes = {facts[key]["code"] for key in report.evidence_ids}
    if (facts and (not codes or report.focus not in codes)) or (
        not facts and (report.focus != "general" or report.evidence_ids)
    ):
        raise ValueError("Focus must cite its measured evidence")
    required = _focus(evidence)
    if (
        required in {"recording_quality", "reference", "alignment", "consolidation"}
        and report.focus != required
    ):
        raise ValueError("Measured quality or consolidation focus takes priority")
    options = COACHING_OPTIONS.get(report.focus)
    if (
        not options
        or report.summary != options["summary"]
        or any(step not in options["steps"] for step in report.steps)
        or len(set(report.steps)) != len(report.steps)
    ):
        raise ValueError("Unbound observation, number or unsupported coaching claim")
    return report


def fallback_advice(evidence: dict) -> Advice:
    focus = _focus(evidence)
    if focus not in COACHING_OPTIONS:
        focus = "general"
    options = COACHING_OPTIONS[focus]
    return Advice(
        focus=focus,
        summary=options["summary"],
        steps=options["steps"],
        evidence_ids=[f["id"] for f in evidence_facts(evidence) if f["code"] == focus][:4],
    )


def render_advice(report: Advice, evidence: dict) -> str:
    facts = {f["id"]: f for f in evidence_facts(evidence)}
    lines = [report.summary]
    for key in report.evidence_ids:
        fact = facts[key]
        span = (
            f"{fact['start_s']:.2f}–{fact['end_s']:.2f}s："
            if fact.get("start_s") is not None and fact.get("end_s") is not None
            else ""
        )
        lines.append(span + fact["text"])
    return "\n\n".join(lines + report.steps)


def guard_advice(raw: str | None, evidence: dict, on_trace=None) -> dict:
    harness = WordAnalysisHarness(
        on_trace, stages=("coach.evidence", "coach.validate"), skill="english-word-coach"
    )
    harness.run("coach.evidence", lambda: evidence_facts(evidence))
    harness.begin("coach.validate")
    mode = "local" if raw is None else "model"
    try:
        report = fallback_advice(evidence) if raw is None else validate_advice(raw, evidence)
    except (ValueError, TypeError):
        report, mode = fallback_advice(evidence), "guarded"
    harness.end("已生成练习建议", "warning" if mode == "guarded" else "completed")
    harness.complete()
    return {
        "advice": report.model_dump(),
        "text": render_advice(report, evidence),
        "mode": mode,
        "trace": harness.trace,
        "harness_version": VERSION,
        "skill_version": harness.skill_version,
    }


def update_word_memory(
    memory: dict | None,
    result: dict | None = None,
    source_id: str | None = None,
    *,
    enabled: bool | None = None,
    clear: bool = False,
) -> dict:
    """Pure projection. API must authorize source ownership and persist atomically."""
    memory = copy.deepcopy(memory or {})
    consent = memory.get("enabled") is True if enabled is None else enabled is True
    output = {"enabled": consent, "facts": [], "version": "word-memory-1.0"}
    if clear or not consent:
        return output
    output["facts"] = memory.get("facts", [])[:20]
    if result is None:
        return output
    score = result.get("score", {})
    total = score.get("total")
    if (
        score.get("status") != "scored"
        or isinstance(total, bool)
        or not isinstance(total, (int, float))
        or not math.isfinite(total)
        or not 0 <= total <= 100
    ):
        return output
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("Memory requires an authorized source_id")
    word, reference = result.get("word", {}), result.get("reference", {})
    if not all(
        (
            word.get("en"),
            reference.get("sha256"),
            word.get("reference_id"),
            score.get("comparison_key"),
            score.get("version"),
        )
    ):
        raise ValueError("Incomplete comparable word result")
    fact = {
        "source_id": source_id,
        "en": word["en"],
        "reference_id": word["reference_id"],
        "reference_sha256": reference["sha256"],
        "version": score["version"],
        "comparison_key": score["comparison_key"],
        "total": total,
        "evidence_ids": [f["id"] for f in result.get("findings", [])],
        "created_at": time.time(),
    }
    output["facts"] = [fact] + [f for f in output["facts"] if f.get("source_id") != source_id][:19]
    return output


def comparable_word_history(memory: dict, result: dict) -> list[dict]:
    if memory.get("enabled") is not True or result.get("score", {}).get("status") != "scored":
        return []
    score, word, reference = result["score"], result["word"], result["reference"]
    return copy.deepcopy(
        [
            f
            for f in memory.get("facts", [])
            if f.get("en") == word["en"]
            and f.get("reference_id") == word["reference_id"]
            and f.get("reference_sha256") == reference["sha256"]
            and f.get("version") == score["version"]
            and f.get("comparison_key") == score["comparison_key"]
        ]
    )
