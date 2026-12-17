from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator, model_validator
from backend.config import settings


Level = Literal["CET-4", "CET-6"]
RaterRole = Literal["strict", "lenient"]
def _writing_model(value: str) -> str:
    if value not in ("deepseek-flash", "deepseek-v4-pro", settings.text_model("writing").model):
        raise ValueError("Unsupported writing model")
    return value


WritingModel = Annotated[str, Field(max_length=200), AfterValidator(_writing_model)]

WRITING_MODELS = [
    {
        "id": "deepseek-flash",
        "name": "DeepSeek V4.1 Flash",
        "description": "Fast default for parallel multi-agent review.",
    },
    {
        "id": "deepseek-v4-pro",
        "name": "DeepSeek V4 Pro",
        "description": "Higher-cost option for more deliberate review.",
    },
]


def score_band(score: int) -> int:
    if score <= 3:
        return 2
    if score <= 6:
        return 5
    if score <= 9:
        return 8
    if score <= 12:
        return 11
    return 14


MAX_TOPIC_CHARS = 4_000
MAX_ESSAY_CHARS = 20_000


class UpgradeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=600, pattern=r"[A-Za-z\p{Han}]")
    level: Level
    model: WritingModel
    goal: Literal["natural", "formal", "concise"]

    @field_validator("text")
    @classmethod
    def trim_text(cls, value: str) -> str:
        return value.strip()


class UpgradeChange(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    before: str = Field(min_length=1, max_length=600)
    after: str = Field(min_length=1, max_length=4000)
    reason: str = Field(max_length=300, pattern=r"\p{Han}")


class UpgradeDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    upgraded: str = Field(max_length=4000, pattern=r"^([^\p{Han}]*[A-Za-z][^\p{Han}]*)?$")
    explanation: str = Field(max_length=600, pattern=r"\p{Han}")
    changes: list[UpgradeChange] = Field(max_length=6)

    @model_validator(mode="after")
    def check_changes(self):
        seen = set()
        for item in self.changes:
            pair = (item.before, item.after)
            if item.before == item.after or item.after not in self.upgraded or pair in seen:
                raise ValueError("Invalid rewrite evidence")
            seen.add(pair)
        return self


class UpgradeFeedback(UpgradeDraft):
    mode: Literal["model"] = "model"
    upgraded: str = Field(min_length=1, max_length=4000, pattern=r"^[^\p{Han}]*[A-Za-z][^\p{Han}]*$")
    changes: list[UpgradeChange] = Field(min_length=1, max_length=6)


class TransitionInput(BaseModel):
    level: Level
    model: WritingModel = "deepseek-flash"
    topic: str = Field(max_length=MAX_TOPIC_CHARS)
    slot: str = Field(min_length=1, max_length=80)
    form: str = Field(min_length=1, max_length=80)
    phrase: str = Field(min_length=1, max_length=500)
    contexts: list[Annotated[str, Field(max_length=4200)]] = Field(min_length=1, max_length=3)

    @model_validator(mode="after")
    def target_in_context(self):
        if any(f"【{self.phrase}】".casefold() not in line.casefold() for line in self.contexts):
            raise ValueError("Missing target phrase")
        return self


class TransitionFeedback(BaseModel):
    passed: bool = Field(strict=True)
    category: Literal["通过", "主谓一致", "动词形式", "介词搭配", "句子成分", "平行结构", "指代衔接", "逻辑衔接", "时态", "拼写与标点", "其他"]
    advice: str = Field(min_length=1, max_length=240)
    suggestion: str = Field(max_length=500)

    @model_validator(mode="after")
    def consistent_result(self):
        if self.passed != (self.category == "通过") or self.passed and self.suggestion.strip():
            raise ValueError("Inconsistent grammar decision")
        return self


class EssayInput(BaseModel):
    use_memory: bool = False
    topic: str = Field(min_length=1, max_length=MAX_TOPIC_CHARS)
    essay: str = Field(min_length=1, max_length=MAX_ESSAY_CHARS)
    level: Level
    model: WritingModel = "deepseek-flash"


class Evidence(BaseModel):
    quote: str = Field(min_length=1, max_length=500)
    category: Literal["task", "content", "coherence", "grammar", "vocabulary", "expression"]
    polarity: Literal["supports", "limits"]
    severity: Literal["minor", "major"]
    explanation: str = Field(min_length=1, max_length=1000)

    @field_validator("quote", mode="before")
    @classmethod
    def truncate_overlong_quote(cls, value: object) -> object:
        # Keep a verbatim prefix; do not discard an otherwise valid review.
        if isinstance(value, str):
            return value[:500]
        return value


class RaterResult(BaseModel):
    rater: RaterRole
    pass_index: int = Field(ge=1, le=5)
    score: int = Field(ge=1, le=15)
    band: int
    decision: str = Field(min_length=1, max_length=2000)
    evidence: list[Evidence] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def normalize_band(self) -> "RaterResult":
        self.band = score_band(self.score)
        return self


class EvidenceReport(BaseModel):
    agent: Literal["language", "task_content", "coherence"]
    findings: list[Evidence] = Field(default_factory=list, max_length=20)
    summary: str = Field(min_length=1, max_length=2000)


class CriticResult(BaseModel):
    disagreement_sources: list[str] = Field(default_factory=list, max_length=10)
    strict_overreach: list[str] = Field(default_factory=list, max_length=10)
    lenient_overreach: list[str] = Field(default_factory=list, max_length=10)
    missed_evidence: list[str] = Field(default_factory=list, max_length=10)
    recommendation: str = Field(min_length=1, max_length=2000)


class GeneratedTopic(BaseModel):
    topic: str = Field(min_length=10, max_length=2000)


class TopicGenerateInput(BaseModel):
    use_memory: bool = False
    level: Level
    # Keep prompt steering bounded so one request cannot combine the entire catalog.
    theme_ids: list[str] = Field(default_factory=list, max_length=3)
    genre_ids: list[str] = Field(default_factory=list, max_length=1)
    custom_requirement: str = Field(default="", max_length=500)
    model: WritingModel = "deepseek-flash"


class DimensionScores(BaseModel):
    content_relevance: int = Field(ge=1, le=15)
    structure_logic: int = Field(ge=1, le=15)
    vocabulary_richness: int = Field(ge=1, le=15)
    grammar_accuracy: int = Field(ge=1, le=15)
    coherence: int = Field(ge=1, le=15)


class FinalResult(BaseModel):
    score: int = Field(ge=1, le=15)
    band: int
    route: Literal["stable_fusion", "chief_examiner", "invalid"]
    summary: str
    model: str = "deepseek-flash"
    strengths: list[str] = Field(default_factory=list)
    priorities: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    dimensions: DimensionScores | None = None

    @model_validator(mode="after")
    def normalize_band(self) -> "FinalResult":
        if self.route != "invalid":
            self.band = score_band(self.score)
        return self
