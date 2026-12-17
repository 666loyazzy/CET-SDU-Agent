import copy
import json

import pytest

from backend.pronunciation_score import evaluate
from backend.pronunciation_harness import validate_advice, evidence_facts, load_skills
from backend.config import PROJECT_ROOT


def measured():
    return {
        "exercise_id": "focus-blue",
        "comparison_key": "fixture",
        "algorithm": {"pitch_floor": 60},
        "selection": {"start_s": 0, "end_s": 3},
        "quality": {"valid_frames": 60, "total_frames": 60, "octave_jumps": 0},
        "metrics": [{"state": "matched"}],
        "words": [
            {"text": word, "start_s": i * 0.5, "end_s": i * 0.5 + 0.4, "energy_dbfs": -20 + i}
            for i, word in enumerate("i wanted the blue one".split())
        ],
        "chart": {
            "time_s": [i / 20 for i in range(60)],
            "semitones": [i / 10 - 3 for i in range(60)],
        },
    }


def test_identical_reference_is_full_match_but_not_phone_accuracy():
    current = measured()
    current["reference"] = {"label": "fixed test reference", "result": copy.deepcopy(current)}
    score = evaluate(current)
    assert score["total"] == 100 and score["status"] == "scored"
    assert all(c["value"] == 100 for c in score["components"])
    assert "音素准确率" in score["unassessed"]


def test_perturbed_measured_pitch_energy_and_timing_reduce_grade():
    current = measured()
    reference = copy.deepcopy(current)
    current["reference"] = {"result": reference}
    current["chart"]["semitones"] = [
        v + (6 if i % 2 else -6) for i, v in enumerate(current["chart"]["semitones"])
    ]
    current["words"][3]["energy_dbfs"] -= 12
    current["words"][1]["end_s"] += 0.2
    assert 0 <= evaluate(current)["total"] < 90


def test_close_target_cannot_receive_perfect_total_for_matching_reference():
    current = measured()
    current["reference"] = {"result": copy.deepcopy(current)}
    current["metrics"][0]["state"] = "close"
    score = evaluate(current)
    assert score["total"] < 100
    assert next(c for c in score["components"] if c["code"] == "target")["value"] == 75


@pytest.mark.parametrize(
    "reason", ["missing_reference", "alignment", "octave", "uncertain", "parameters"]
)
def test_grade_quality_gates_never_invent_a_total(reason):
    current = measured()
    current["reference"] = {"result": copy.deepcopy(current)}
    if reason == "missing_reference":
        current.pop("reference")
    elif reason == "alignment":
        current["words"] = []
    elif reason == "octave":
        current["quality"]["octave_jumps"] = 1
    elif reason == "uncertain":
        current["metrics"][0]["state"] = "uncertain"
    else:
        current["algorithm"]["pitch_floor"] = 100
    score = evaluate(current)
    assert score["total"] is None and score["reason"]


def evidence():
    data = {
        "exercise": {"kind": "word_stress"},
        "alignment": {"status": "aligned"},
        "findings": [
            {
                "issue_code": "word_stress",
                "state": "matched",
                "evidence": "Measured vowel prominence.",
                "start_s": 0.1,
                "end_s": 0.5,
            }
        ],
    }
    data["facts"] = evidence_facts(data)
    return data


def report():
    return {
        "focus": "word_stress",
        "summary": "Keep the first syllable clear.",
        "evidence_ids": ["finding:0"],
        "steps": ["Listen to the reference.", "Repeat the current word naturally."],
    }


def test_harness_loads_versioned_skills_and_validates_grounded_json():
    instruction, digest, versions = load_skills(PROJECT_ROOT)
    assert len(digest) == 12 and len(versions) == 2
    assert "evidence_ids" in instruction
    assert validate_advice(json.dumps(report()), evidence()).focus == "word_stress"


@pytest.mark.parametrize(
    "bad",
    [
        "invented_grade",
        "unbound_number",
        "unknown_evidence",
        "extra_grade_field",
        "wrong_focus",
        "missing_evidence",
        "oversized_summary",
    ],
)
def test_harness_rejects_structurally_or_semantically_unbound_output(bad):
    data = report()
    if bad == "invented_grade":
        data["summary"] = "Your score is 100."
    elif bad == "unbound_number":
        data["summary"] = "Your pitch is 999 Hz."
    elif bad == "unknown_evidence":
        data["evidence_ids"] = ["finding:999"]
    elif bad == "extra_grade_field":
        data["total"] = 100
    elif bad == "wrong_focus":
        data["focus"] = "intonation"
    elif bad == "missing_evidence":
        data["evidence_ids"] = []
    else:
        data["summary"] = "x" * 321
    with pytest.raises(ValueError):
        validate_advice(json.dumps(data), evidence())


def test_failed_alignment_forbids_specific_stress_verdicts():
    data = evidence()
    data["alignment"]["status"] = "unavailable"
    with pytest.raises(ValueError):
        validate_advice(json.dumps(report()), data)


@pytest.mark.parametrize("state", ["close", "adjust", "uncertain"])
def test_nonmatching_evidence_cannot_become_a_positive_verdict(state):
    data = evidence()
    data["facts"][0]["state"] = state
    advice = report()
    advice["summary"] = "Your pronunciation meets the target."
    with pytest.raises(ValueError):
        validate_advice(json.dumps(advice), data)
