from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

Module = Literal["listening", "reading"]
AgentRole = Literal["evidence", "skill", "behavior", "coach"]

CAUSE_LABELS: dict[str, str] = {
    "evidence_mislocation": "原文定位偏差",
    "distractor_trap": "干扰项辨析失误",
    "paraphrase_gap": "同义转述未识别",
    "vocabulary": "词汇或熟词生义",
    "grammar_syntax": "句法理解障碍",
    "part_of_speech": "词性判断失误",
    "collocation": "固定搭配不熟",
    "inference": "推理链不完整",
    "main_idea": "主旨概括偏差",
    "author_attitude": "作者态度判断偏差",
    "sound_mapping": "声音与词形映射不稳",
    "connected_speech": "连读、弱读或失爆识别困难",
    "short_term_memory": "关键信息保持不足",
    "attention": "注意焦点偏移",
    "processing_speed": "信息处理速度未跟上",
    "question_strategy": "题型策略使用不当",
    "insufficient_evidence": "证据不足，暂不归因",
}


class WrongAnswerContext(BaseModel):
    module: Module
    attempt_id: str
    q_no: int
    level: str
    exercise_type: str
    question: str
    options: dict[str, str] = Field(default_factory=dict)
    user_answer: str
    correct_answer: str
    selected_text: str = ""
    correct_text: str = ""
    source_text: str
    stored_evidence: str = ""
    stored_explanation: str = ""
    ability_tags: list[str] = Field(default_factory=list)
    behavior: dict[str, object] = Field(default_factory=dict)
    probe_trace: list[dict[str, object]] = Field(default_factory=list)


class CauseCandidate(BaseModel):
    code: str
    label: str
    confidence: float = Field(ge=0, le=1)
    basis_zh: str = Field(min_length=2, max_length=500)

    @model_validator(mode="after")
    def known_cause(self):
        if self.code not in CAUSE_LABELS:
            raise ValueError("unsupported cause code")
        self.label = CAUSE_LABELS[self.code]
        return self


class AgentOpinion(BaseModel):
    agent: AgentRole
    title: str = Field(min_length=2, max_length=40)
    finding_zh: str = Field(min_length=4, max_length=800)
    evidence: list[str] = Field(default_factory=list, max_length=4)
    causes: list[CauseCandidate] = Field(default_factory=list, max_length=3)
    suggestions: list[str] = Field(default_factory=list, max_length=4)
    confidence: float = Field(ge=0, le=1)
    used_model: bool = True


class AdviceItem(BaseModel):
    title: str = Field(min_length=2, max_length=60)
    action: str = Field(min_length=4, max_length=500)
    rationale: str = Field(min_length=4, max_length=500)


class DiagnosisReport(BaseModel):
    module: Module
    attempt_id: str
    q_no: int
    generated_by: Literal["multi_agent", "hybrid", "rule_fallback"]
    summary_zh: str = Field(min_length=4, max_length=1000)
    primary_cause: CauseCandidate
    candidate_causes: list[CauseCandidate] = Field(min_length=1, max_length=5)
    agent_views: list[AgentOpinion] = Field(min_length=4, max_length=4)
    advice: list[AdviceItem] = Field(min_length=1, max_length=4)
    next_step_zh: str = Field(min_length=4, max_length=500)
    disagreement_note: str = Field(default="", max_length=500)
    limitations: list[str] = Field(default_factory=list, max_length=4)
    cached: bool = False
