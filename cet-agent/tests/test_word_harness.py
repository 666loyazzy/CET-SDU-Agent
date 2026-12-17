import copy
import hashlib
import json

import pytest

from backend.word_pronunciation_harness import (
    COACHING_OPTIONS,
    ROOT,
    SKILLS,
    WordAnalysisHarness,
    comparable_word_history,
    evidence_facts,
    fallback_advice,
    guard_advice,
    load_skills,
    render_advice,
    update_word_memory,
    validate_advice,
)


def measured():
    return {
        "word": {"en": "access", "reference_id": "access-zira"},
        "reference": {"sha256": "a" * 64},
        "score": {
            "status": "scored",
            "version": "word-test-1",
            "total": 73.2,
            "comparison_key": "comparable",
        },
        "findings": [
            {
                "id": "phone:0",
                "code": "phoneme_segment",
                "label": "/æ/ 片段",
                "evidence": "对应片段的时长比 1.20，频谱距离 0.90。",
                "action": "交替回听片段。",
                "start_s": 0.1,
                "end_s": 0.3,
                "priority": 50,
            }
        ],
    }


def report():
    options = COACHING_OPTIONS["phoneme_segment"]
    return {
        "focus": "phoneme_segment",
        "summary": options["summary"],
        "steps": options["steps"],
        "evidence_ids": ["phone:0"],
    }


def strong_result():
    result = measured()
    result["score"].update(
        total=90,
        components=[
            {"code": "duration", "label": "整体时长", "value": 95},
            {"code": "acoustic_similarity", "label": "声音轮廓", "value": 85},
        ],
    )
    result["findings"] = [
        {"id": "word:duration", "code": "duration", "evidence": "时长比 1.00。", "priority": 0}
    ]
    result["quality"] = {"usable": True, "content_status": "unverified"}
    result["alignment"] = {"status": "aligned"}
    result["selection"] = {"start_s": 0.1, "end_s": 0.8}
    return result


def test_strong_measured_result_prioritizes_bound_consolidation_without_inventing_weakness():
    result = strong_result()
    before = copy.deepcopy(result)
    advice = fallback_advice(result)
    assert advice.focus == "consolidation"
    assert advice.evidence_ids == ["word:consolidation"]
    assert validate_advice(advice.model_dump_json(), result) == advice
    rendered = render_advice(advice, result)
    assert "整体时长 95.0" in rendered and "声音轮廓 85.0" in rendered
    assert "单词跟读分 90.0" in rendered
    assert "自然跟读" in rendered
    assert result == before
    old_advice = {
        **COACHING_OPTIONS["duration"],
        "focus": "duration",
        "evidence_ids": ["word:duration"],
    }
    with pytest.raises(ValueError, match="consolidation"):
        validate_advice(json.dumps(old_advice), result)
    assert guard_advice(json.dumps(old_advice), result)["advice"]["focus"] == "consolidation"


@pytest.mark.parametrize(
    "change",
    [
        "low_total",
        "low_component",
        "unscored",
        "missing_total",
        "nan",
        "bool",
        "empty_components",
        "missing_acoustic",
        "quality",
        "mismatch",
        "alignment",
        "segment",
    ],
)
def test_consolidation_requires_all_measured_thresholds_and_quality_gates(change):
    result = strong_result()
    forged = fallback_advice(result).model_dump_json()
    if change == "low_total":
        result["score"]["total"] = 89.9
    elif change == "low_component":
        result["score"]["components"][1]["value"] = 84.9
    elif change == "unscored":
        result["score"]["status"] = "unavailable"
    elif change in {"missing_total", "nan", "bool"}:
        result["score"]["total"] = {"missing_total": None, "nan": float("nan"), "bool": True}[
            change
        ]
    elif change == "empty_components":
        result["score"]["components"] = []
    elif change == "missing_acoustic":
        result["score"]["components"].pop()
    elif change == "quality":
        result["quality"]["usable"] = False
    elif change == "mismatch":
        result["quality"]["content_status"] = "mismatch_concern"
    elif change == "alignment":
        result["alignment"]["status"] = "unavailable"
    else:
        result["phonemes"] = [{"status": "adjust"}]
    # A stale or injected positive finding cannot bypass re-derivation.
    result["findings"].append(
        {
            "id": "word:consolidation",
            "code": "consolidation",
            "evidence": "injected",
            "priority": 999,
        }
    )
    assert not any(f["code"] == "consolidation" for f in evidence_facts(result))
    assert fallback_advice(result).focus != "consolidation"
    with pytest.raises(ValueError):
        validate_advice(forged, result)


def test_hashes_actual_skill_bytes_and_ordered_execution():
    instruction, digest, versions = load_skills()
    assert "coaching_options" in instruction and len(digest) == 64
    for name in SKILLS:
        text = (ROOT / "skill" / name / "SKILL.md").read_text(encoding="utf-8")
        assert versions[name] == hashlib.sha256(text.encode()).hexdigest()
    events = []
    harness = WordAnalysisHarness(events.append, stages=("a", "b"))
    with pytest.raises(RuntimeError):
        harness.begin("b")
    harness.begin("a")
    with pytest.raises(RuntimeError):
        harness.begin("b")
    harness.end()
    harness.skip("b", "No observation")
    harness.complete()
    assert events[0][0]["status"] == "running"
    assert events[-1][-1]["status"] == "skipped"
    assert all(e["finished_at"] >= e["started_at"] for e in harness.trace)


def test_failed_stage_cannot_resume_or_complete():
    harness = WordAnalysisHarness(stages=("a", "b"))
    with pytest.raises(ValueError):
        harness.run("a", lambda: (_ for _ in ()).throw(ValueError("bad audio")))
    assert harness.trace[-1]["status"] == "failed"
    with pytest.raises(RuntimeError):
        harness.begin("b")
    with pytest.raises(RuntimeError):
        harness.complete()


def test_grounded_choices_render_only_server_evidence_numbers():
    evidence = measured()
    advice = validate_advice(json.dumps(report()), evidence)
    assert advice.focus == "phoneme_segment"
    text = render_advice(advice, evidence)
    assert "1.20" in text and "0.10–0.30s" in text
    assert evidence_facts(evidence)[0]["id"] == "phone:0"


@pytest.mark.parametrize(
    "change",
    [
        "grade",
        "number",
        "chinese_number",
        "substitution",
        "confidence",
        "heard",
        "extra",
        "fake_evidence",
        "empty_evidence",
        "duplicate_evidence",
        "focus",
        "same_step",
    ],
)
def test_unbound_model_claims_and_contract_changes_rejected(change):
    data = report()
    claims = {
        "grade": "你的得分为 99。",
        "number": "频率为 999 Hz。",
        "chinese_number": "你的准确率为百分之百。",
        "substitution": "你把 /æ/ 读成了 /e/。",
        "confidence": "Your pronunciation is fully correct.",
        "heard": "I heard a missing consonant.",
    }
    if change in claims:
        data["summary"] = claims[change]
    elif change == "extra":
        data["score"] = 100
    elif change == "fake_evidence":
        data["evidence_ids"] = ["phone:99"]
    elif change == "empty_evidence":
        data["evidence_ids"] = []
    elif change == "duplicate_evidence":
        data["evidence_ids"] *= 2
    elif change == "focus":
        data["focus"] = "pitch_contour"
    else:
        data["steps"] = [data["steps"][0]] * 2
    with pytest.raises(ValueError):
        validate_advice(json.dumps(data), measured())


def test_model_cannot_override_quality_gate_or_supply_its_own_facts():
    result = measured()
    result["findings"].append(
        {
            "id": "gate:recording_quality",
            "code": "recording_quality",
            "evidence": "录音接近静音。",
            "priority": 100,
        }
    )
    result["facts"] = [{"id": "invented", "code": "phoneme_segment"}]
    with pytest.raises(ValueError):
        validate_advice(json.dumps(report()), result)
    assert fallback_advice(result).focus == "recording_quality"


def test_duplicate_json_keys_and_non_json_guard_to_measured_fallback():
    raw = json.dumps(report())[:-1] + ', "summary":"Your score is 100"}'
    with pytest.raises(ValueError):
        validate_advice(raw, measured())
    guarded = guard_advice("not-json", measured())
    assert guarded["mode"] == "guarded"
    assert guarded["advice"]["evidence_ids"] == ["phone:0"]
    assert guarded["trace"][-1]["status"] == "warning"
    assert guard_advice(None, measured())["mode"] == "local"
    assert guard_advice(json.dumps(report()), measured())["mode"] == "model"
    assert fallback_advice({}).focus == "general"


def test_memory_default_off_explicit_consent_clear_and_no_input_mutation():
    result = measured()
    assert update_word_memory(None, result, "practice-1")["facts"] == []
    memory = update_word_memory(None, result, "practice-1", enabled=True)
    assert len(memory["facts"]) == 1
    before = copy.deepcopy(memory)
    assert update_word_memory(memory, enabled=False)["facts"] == []
    assert update_word_memory(memory, result, "practice-2", clear=True)["facts"] == []
    assert memory == before
    with pytest.raises(ValueError):
        update_word_memory(memory, result)
    unscored = copy.deepcopy(result)
    unscored["score"]["total"] = None
    assert update_word_memory(memory, unscored, "practice-2") == memory


@pytest.mark.parametrize("change", ["word", "reference", "version", "key", "off"])
def test_history_requires_same_word_reference_version_dimensions_and_consent(change):
    result = measured()
    memory = update_word_memory(None, result, "practice-1", enabled=True)
    assert len(comparable_word_history(memory, result)) == 1
    if change == "word":
        result["word"]["en"] = "cat"
    elif change == "reference":
        result["reference"]["sha256"] = "b" * 64
    elif change == "version":
        result["score"]["version"] = "next"
    elif change == "key":
        result["score"]["comparison_key"] = "other-dimensions"
    else:
        memory["enabled"] = False
    assert comparable_word_history(memory, result) == []


def test_memory_deduplicates_source_and_bounds_retention():
    result = measured()
    memory = update_word_memory(None, enabled=True)
    for index in range(25):
        memory = update_word_memory(memory, result, f"practice-{index}")
    assert len(memory["facts"]) == 20
    memory = update_word_memory(memory, result, "practice-24")
    assert len(memory["facts"]) == 20
    assert len({f["source_id"] for f in memory["facts"]}) == 20
