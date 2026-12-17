import pytest
from pydantic import ValidationError

from backend.writing.graph import _cluster_evidence, build_writing_graph
from backend.writing.schemas import EssayInput, score_band


ESSAY = {
    "topic": "Should students use AI to support learning?",
    "essay": (
        "Students can use AI as a learning assistant when they remain responsible for their work. "
        "It can explain difficult ideas and offer practice, but students should verify every answer. "
        "Schools should also teach ethical use so that technology supports rather than replaces thought. "
        "With clear rules, AI can improve access to useful feedback and help students learn independently."
    ),
    "level": "CET-4",
    "model": "deepseek-flash",
}


class FakeRunner:
    def __init__(self, disputed: bool = False):
        self.disputed = disputed

    async def rate(self, essay: dict, role: str, pass_index: int) -> dict:
        score = (7 if role == "strict" else 12) if self.disputed else (10 if role == "strict" else 11)
        return {
            "rater": role,
            "pass_index": pass_index,
            "score": score,
            "band": score_band(score),
            "decision": "Rubric-aligned test decision.",
            "evidence": [{
                "quote": "Students can use AI as a learning assistant",
                "category": "task",
                "polarity": "supports",
                "severity": "minor",
                "explanation": "The essay directly addresses the topic.",
            }],
        }

    async def evidence(self, essay: dict, agent: str, rater_results: list[dict]) -> dict:
        return {
            "agent": agent,
            "findings": [{
                "quote": "students should verify every answer",
                "category": "content",
                "polarity": "supports",
                "severity": "minor",
                "explanation": "A concrete supporting point is present.",
            }],
            "summary": "Evidence checked.",
        }

    async def critic(self, essay: dict, rater_results: list[dict], reports: list[dict]) -> dict:
        return {
            "disagreement_sources": ["Different treatment of language errors."],
            "strict_overreach": [],
            "lenient_overreach": [],
            "missed_evidence": [],
            "recommendation": "Use the holistic anchor band.",
        }

    async def adjudicate(self, essay: dict, rater_results: list[dict], reports: list[dict], critic: dict) -> dict:
        return {
            "score": 10,
            "band": 11,
            "route": "chief_examiner",
            "summary": "Dispute resolved.",
            "strengths": ["Relevant content."],
            "priorities": ["Improve language accuracy."],
            "evidence": [],
        }

    async def generate_topic(
        self, level: str, theme_labels: list[str], genre_labels: list[str], custom: str
    ) -> dict:
        return {"topic": f"Test topic for {level} on {theme_labels or 'any'}."}

    async def score_dimensions(
        self, essay: dict, final_score: int, evidence: list[dict]
    ) -> dict:
        return {
            "content_relevance": final_score,
            "structure_logic": final_score,
            "vocabulary_richness": final_score,
            "grammar_accuracy": final_score,
            "coherence": final_score,
        }


@pytest.mark.asyncio
async def test_stable_path_skips_specialists():
    graph = build_writing_graph(FakeRunner())
    result = await graph.ainvoke(
        {"essay": ESSAY}, config={"configurable": {"thread_id": "stable-test"}}
    )
    assert result["final_result"]["route"] == "stable_fusion"
    assert result["final_result"]["model"] == "deepseek-flash"
    assert result["final_result"]["dimensions"] is not None
    assert "critic" not in result


@pytest.mark.asyncio
async def test_disputed_path_adds_passes_and_adjudicates():
    graph = build_writing_graph(FakeRunner(disputed=True))
    result = await graph.ainvoke(
        {"essay": ESSAY}, config={"configurable": {"thread_id": "disputed-test"}}
    )
    assert len(result["strict_results"]) == 5
    assert len(result["lenient_results"]) == 5
    assert result["final_result"]["route"] == "chief_examiner"
    assert result["final_result"]["model"] == "deepseek-flash"


def test_only_supported_writing_models_are_accepted():
    payload = {**ESSAY, "model": "deepseek-v4-pro"}
    assert EssayInput.model_validate(payload).model == "deepseek-v4-pro"
    with pytest.raises(ValidationError):
        EssayInput.model_validate({**payload, "model": "made-up-model"})


def test_cluster_evidence_merges_similar_explanations():
    evidence = [
        {
            "quote": "he go to school",
            "category": "grammar",
            "polarity": "limits",
            "severity": "major",
            "explanation": "主谓不一致，第三人称单数动词缺少 -s。",
        },
        {
            "quote": "she run fast",
            "category": "grammar",
            "polarity": "limits",
            "severity": "major",
            "explanation": "主谓不一致，第三人称单数动词缺少 -s。",
        },
        {
            "quote": "clear thesis statement",
            "category": "task",
            "polarity": "supports",
            "severity": "minor",
            "explanation": "论点清晰，直接回应题目。",
        },
    ]
    clustered = _cluster_evidence(evidence)
    assert len(clustered) == 2
    grammar_entry = next(e for e in clustered if e["category"] == "grammar")
    assert grammar_entry["quote"] == "he go to school"
    assert "同样问题也见" in grammar_entry["explanation"]
    assert "'she run fast'" in grammar_entry["explanation"]


def test_cluster_evidence_keeps_different_polarity_separate():
    evidence = [
        {
            "quote": "quote a",
            "category": "content",
            "polarity": "supports",
            "severity": "minor",
            "explanation": "论据支撑主题。",
        },
        {
            "quote": "quote b",
            "category": "content",
            "polarity": "limits",
            "severity": "minor",
            "explanation": "论据支撑主题。",
        },
    ]
    clustered = _cluster_evidence(evidence)
    assert len(clustered) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("level,count,warning", [
    ("CET-4", 180, False), ("CET-4", 181, True),
    ("CET-6", 200, False), ("CET-6", 201, True),
])
async def test_writing_guidance_matches_mock_limits(level, count, warning):
    text = " ".join((ESSAY["essay"].split() * 5)[:count])
    essay = {**ESSAY, "level": level, "essay": text}
    result = await build_writing_graph(FakeRunner()).ainvoke(
        {"essay": essay}, config={"configurable": {"thread_id": "length-test"}}
    )
    assert bool(result["precheck"]["warnings"]) is warning
