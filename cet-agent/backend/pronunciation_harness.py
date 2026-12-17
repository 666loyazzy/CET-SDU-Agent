"""Executable advice contract: model explains evidence; server alone owns grades."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

VERSION = "english-advice-harness-1.0"
SKILLS = ("english-pronunciation-evaluation", "english-pronunciation-coach")


class Advice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    focus: Literal[
        "general",
        "alignment",
        "recording_quality",
        "word_stress",
        "sentence_stress",
        "intonation",
        "rhythm",
        "phrase_boundary",
    ]
    summary: str = Field(min_length=1, max_length=320)
    evidence_ids: list[str] = Field(default_factory=list, max_length=4)
    steps: list[str] = Field(min_length=2, max_length=4)

    @field_validator("steps")
    @classmethod
    def short_steps(cls, values):
        if any(not v.strip() or len(v) > 180 for v in values):
            raise ValueError("Practice steps must be short and nonempty")
        return values


def load_skills(project_root: Path):
    texts, versions = [], {}
    for name in SKILLS:
        text = (project_root / "skill" / name / "SKILL.md").read_text(encoding="utf-8")
        if not text.startswith("---") or "evidence_ids" not in text:
            raise ValueError("Invalid pronunciation skill")
        versions[name] = hashlib.sha256(text.encode()).hexdigest()[:12]
        texts.append(text)
    digest = hashlib.sha256(json.dumps(versions, sort_keys=True).encode()).hexdigest()[:12]
    instruction = (
        "\n\n".join(texts)
        + "\nReturn ONLY a JSON object conforming to this schema:\n"
        + json.dumps(Advice.model_json_schema(), ensure_ascii=False)
    )
    return instruction, digest, versions


def evidence_facts(evidence: dict) -> list[dict]:
    return [
        {
            "id": f"finding:{i}",
            "state": finding.get("state", "uncertain"),
            "code": finding.get("issue_code", "general"),
            "text": finding.get("evidence", ""),
            "start_s": finding.get("start_s"),
            "end_s": finding.get("end_s"),
        }
        for i, finding in enumerate(evidence.get("findings", []))
    ]


def validate_advice(raw: str, evidence: dict) -> Advice:
    if len(raw) > 10000:
        raise ValueError("Model report too large")
    report = Advice.model_validate_json(raw)
    facts = {fact["id"]: fact for fact in evidence.get("facts", [])}
    if len(report.evidence_ids) != len(set(report.evidence_ids)) or any(
        key not in facts for key in report.evidence_ids
    ):
        raise ValueError("Unknown or duplicate evidence")
    if facts and not report.evidence_ids:
        raise ValueError("Measured feedback requires evidence")
    allowed = {"general", "recording_quality", "alignment", evidence["exercise"]["kind"]}
    if evidence["exercise"]["kind"] == "rhythm":
        allowed.add("phrase_boundary")
    if report.focus not in allowed:
        raise ValueError("Focus outside current exercise")
    if not facts and report.focus != "general":
        raise ValueError("No acoustic evidence for a specific judgement")
    alignment = evidence.get("alignment") or {}
    if alignment.get("status") == "unavailable" and report.focus != "alignment":
        raise ValueError("Unavailable alignment forbids text-specific claims")
    narrative = "\n".join([report.summary, *report.steps])
    # Numbers and assessment claims are rendered from immutable server facts, not prose.
    if re.search(
        r"(?<![A-Za-z])[-+]?\d|\b(?:score|grade|accuracy|CET|IELTS|TOEFL)\b|得分|分数|成绩|准确率|正确率|百分之|漏读|漏词|音素准确|我听到|I heard|I listened",
        narrative,
        re.I,
    ):
        raise ValueError("Model attempted an unbound measurement or grading claim")
    if any(facts[key]["state"] != "matched" for key in report.evidence_ids) and re.search(
        r"发音正确|符合目标|已达标|pronounced correctly|fully correct|meets the target",
        narrative,
        re.I,
    ):
        raise ValueError("Uncertainty cannot become a positive verdict")
    return report


def fallback_advice(evidence: dict) -> Advice:
    facts = evidence.get("facts", [])
    alignment = evidence.get("alignment") or {}
    focus = (
        "alignment"
        if alignment.get("status") == "unavailable"
        else evidence["exercise"]["kind"]
        if facts
        else "general"
    )
    summary = (
        facts[0]["text"]
        if facts
        else "先按当前题目听示范、完整跟读；提交录音后再结合实际曲线分析。"
    )
    return Advice(
        focus=focus,
        summary=summary[:320],
        evidence_ids=[facts[0]["id"]] if facts else [],
        steps=["完整回听当前题目，确认录音和选区一致。", evidence["exercise"]["tip"][:180]],
    )


def render_advice(report: Advice, evidence: dict) -> str:
    facts = {f["id"]: f for f in evidence.get("facts", [])}
    lines = [report.summary]
    for key in report.evidence_ids:
        fact = facts[key]
        span = (
            f"{fact['start_s']:.2f}–{fact['end_s']:.2f}s："
            if fact.get("start_s") is not None and fact.get("end_s") is not None
            else ""
        )
        lines.append(span + fact["text"])
    lines.extend(f"{'①②③④'[i]} {step}" for i, step in enumerate(report.steps))
    return "\n\n".join(dict.fromkeys(lines))
