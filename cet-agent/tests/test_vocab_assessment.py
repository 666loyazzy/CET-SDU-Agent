"""Sampling and memory invariants; this suite does not assert psychometric calibration."""

import copy
import json
import math
import random
from types import SimpleNamespace

import pytest

from backend.vocab import assessment as a


@pytest.fixture
def assessment_store(tmp_path, monkeypatch):
    real = a.load_catalog("cet4")
    catalog = {
        "items": copy.deepcopy(real["items"][:60]),
        "domain": {**real["domain"], "size": 60, "catalog_total": 60, "excluded": 0},
    }
    monkeypatch.setattr(a, "database_path", lambda: tmp_path / "assessment.sqlite3")
    monkeypatch.setattr(
        a, "load_catalog", lambda book: {**catalog, "domain": {**catalog["domain"], "book": book}}
    )
    return catalog


def internal(owner, assessment_id):
    with a.database() as db:
        return a._load(db, owner, assessment_id)


def finish(owner, state, *, correct=True):
    while state["status"] != "completed":
        saved = internal(owner, state["id"])
        q = saved["questions"][len(saved["answers"])]
        state = a.answer(owner, state["id"], q["id"], q["correct_id"] if correct else None)
    return state


def test_every_population_group_has_a_random_audit_sample(assessment_store):
    items = assessment_store["items"]
    known = {item["en"] for item in items[::2]}
    selected, strata = a.sample_plan(items, known, random.Random(1))
    assert len(selected) == 18
    assert len({x["item"]["en"] for x in selected}) == 18
    assert sum(s["population"] for s in strata) == len(items)
    assert len(strata) == 6
    assert all(0 < s["sampled"] <= s["population"] for s in strata)
    assert any(x["known"] for x in selected) and any(not x["known"] for x in selected)
    other, _ = a.sample_plan(items, known, random.Random(2))
    assert [x["item"]["en"] for x in selected] != [x["item"]["en"] for x in other]


def test_hypergeometric_bounds_have_at_least_nominal_finite_population_coverage():
    N, n = 12, 4
    for successes in range(N + 1):
        coverage = 0.0
        for observed in range(max(0, n - (N - successes)), min(n, successes) + 1):
            probability = (
                math.comb(successes, observed)
                * math.comb(N - successes, n - observed)
                / math.comb(N, n)
            )
            lo, hi = a.hypergeometric_interval(observed, n, N)
            if lo <= successes <= hi:
                coverage += probability
        assert coverage >= 0.95 - 1e-9
    assert a.hypergeometric_interval(3, 7, 7) == (3, 3)
    lo, hi = a.hypergeometric_interval(0, 3, 100)
    assert lo == 0 and hi > 0
    lo, hi = a.hypergeometric_interval(3, 3, 100)
    assert lo < 100 and hi == 100


def test_estimate_uses_population_weights_and_audits_instead_of_assuming_known_words():
    strata = [
        {"id": "known", "known": True, "population": 900, "sampled": 2},
        {"id": "new", "known": False, "population": 100, "sampled": 8},
    ]
    questions = [
        {"id": str(i), "kind": "sample", "stratum": "known" if i < 2 else "new"} for i in range(10)
    ]
    answers = {str(i): {"correct": i != 1, "option_id": "option"} for i in range(10)}
    result = a.estimate(strata, questions, answers)
    assert result["estimate"]["value"] == 400
    assert result["estimate"]["lower"] <= 400 <= result["estimate"]["upper"]
    assert result["audit"]["known_sampled"] == 2 and result["audit"]["known_correct"] == 1
    questions.append({"id": "confirmation", "kind": "confirmation"})
    answers["confirmation"] = {"correct": False, "option_id": "wrong"}
    assert a.estimate(strata, questions, answers) == result


def test_unknown_is_zero_but_incorrect_choice_has_guessing_penalty():
    strata = [{"id": "one", "known": False, "population": 4, "sampled": 4}]
    questions = [{"id": str(i), "kind": "sample", "stratum": "one"} for i in range(4)]
    answers = {
        str(i): {"correct": i < 2, "option_id": "choice" if i < 2 else None} for i in range(4)
    }
    assert a.estimate(strata, questions, answers)["estimate"]["value"] == 2
    for i in (2, 3):
        answers[str(i)]["option_id"] = "wrong"
    assert a.estimate(strata, questions, answers)["estimate"]["value"] == 1


def test_start_and_answers_are_idempotent_and_keys_stay_server_side(assessment_store):
    state = a.start("owner-a", "cet4", "request-0001")
    assert state == a.start("owner-a", "cet4", "request-0001")
    public = json.dumps(state)
    assert all(
        secret not in public
        for secret in ["correct_id", "distractors", "zh_full", "stratum", "revision"]
    )
    saved = internal("owner-a", state["id"])
    q = saved["questions"][0]
    assert len({x["text"] for x in q["options"]}) == 4
    next_state = a.answer("owner-a", state["id"], q["id"], q["correct_id"])
    assert a.answer("owner-a", state["id"], q["id"], q["correct_id"]) == next_state
    assert len(internal("owner-a", state["id"])["answers"]) == 1
    assert a.memory("owner-a", "cet4")["verified_count"] == 0
    with pytest.raises(a.AssessmentError) as changed:
        a.answer("owner-a", state["id"], q["id"], None)
    assert changed.value.status == 409
    with pytest.raises(a.AssessmentError) as other_owner:
        a.get("owner-b", state["id"])
    assert other_owner.value.status == 404
    with pytest.raises(a.AssessmentError):
        a.answer("owner-a", state["id"], saved["questions"][2]["id"], None)
    with pytest.raises(a.AssessmentError):
        a.answer("owner-a", state["id"], saved["questions"][1]["id"], "not-an-option")


def test_only_individually_confirmed_words_filter_and_settings_restore_them(assessment_store):
    state = finish("owner-a", a.start("owner-a", "cet4", "request-0001"))
    assert state["progress"]["answered"] == 24
    assert state["result"]["sample_size"] == 18
    assert state["result"]["confirmation_count"] == 6
    memory = a.memory("owner-a", "cet4")
    assert memory["verified_count"] == 6
    assert len(a.verified_easy("owner-a", "cet4")) == 6
    assert a.verified_easy("owner-b", "cet4") == set()
    assert a.verified_easy("owner-a", "cet6") == set()
    assert all(len(w["source_ids"]) == 2 for w in memory["verified_words"])
    assert memory["latest_estimate"]["estimate"]["value"] == 60
    assert memory["latest_estimate"]["estimate"]["lower"] < 60
    a.update_memory("owner-a", "cet4", skip_verified=False)
    assert a.verified_easy("owner-a", "cet4") == set()
    assert a.memory("owner-a", "cet4")["verified_count"] == 6
    a.update_memory("owner-a", "cet4", skip_verified=True)
    assert len(a.verified_easy("owner-a", "cet4")) == 6
    assert a.latest("owner-b", "cet4")["assessment"] is None


def test_known_audit_failure_revokes_only_the_observed_word(assessment_store):
    finish("owner-a", a.start("owner-a", "cet4", "first-test"))
    before = a.verified_easy("owner-a", "cet4")
    state = a.start("owner-a", "cet4", "audit-test")
    saved = internal("owner-a", state["id"])
    audited = {q["en"] for q in saved["questions"] if q["known"]}
    assert audited
    result = finish("owner-a", state, correct=False)
    assert result["result"]["audit"]["known_sampled"] == len(audited)
    assert result["progress"]["answered"] == 18
    assert a.verified_easy("owner-a", "cet4") == before - audited


@pytest.mark.parametrize("action", ["clear", "disable"])
def test_pre_clear_or_disabled_inflight_tests_cannot_repopulate_memory(assessment_store, action):
    state = a.start("owner-a", "cet4", "inflight-test")
    if action == "clear":
        a.update_memory("owner-a", "cet4", clear=True)
    else:
        a.update_memory("owner-a", "cet4", enabled=False)
        a.update_memory("owner-a", "cet4", enabled=True)
    done = finish("owner-a", state)
    assert not done["result"]["memory_synced"]
    assert a.memory("owner-a", "cet4")["verified_count"] == 0
    assert a.memory("owner-a", "cet4")["latest_estimate"] is None


def test_new_test_after_clear_can_sync_but_cleared_history_stays_excluded(assessment_store):
    finish("owner-a", a.start("owner-a", "cet4", "first-test"))
    a.update_memory("owner-a", "cet4", clear=True)
    assert a.memory_summary("owner-a", "cet4")["latest_estimate"] is None
    done = finish("owner-a", a.start("owner-a", "cet4", "new-test"))
    assert done["result"]["memory_synced"]
    assert a.memory("owner-a", "cet4")["latest_estimate"]["assessment_id"] == done["id"]


def test_bank_change_stops_confirmation_instead_of_mixing_domains(assessment_store, monkeypatch):
    state = a.start("owner-a", "cet4", "bank-change")
    for _ in range(17):
        saved = internal("owner-a", state["id"])
        q = saved["questions"][len(saved["answers"])]
        state = a.answer("owner-a", state["id"], q["id"], None)
    changed = copy.deepcopy(assessment_store)
    changed["domain"]["catalog_version"] = "changed"
    monkeypatch.setattr(a, "load_catalog", lambda book: changed)
    with pytest.raises(a.AssessmentError) as error:
        a.answer("owner-a", state["id"], state["question"]["id"], None)
    assert error.value.status == 409
    assert len(internal("owner-a", state["id"])["answers"]) == 17


def test_disabling_and_reenabling_does_not_resurrect_verified_words_or_estimate(assessment_store):
    finish("owner-a", a.start("owner-a", "cet4", "before-disable"))
    assert a.memory("owner-a", "cet4")["verified_count"] == 6
    a.update_memory("owner-a", "cet4", enabled=False)
    restored = a.update_memory("owner-a", "cet4", enabled=True)
    assert restored["verified_words"] == [] and restored["latest_estimate"] is None
    assert a.verified_easy("owner-a", "cet4") == set()
    with a.database() as db:
        assert (
            db.execute("SELECT count(*) FROM assessed_words WHERE owner='owner-a'").fetchone()[0]
            == 0
        )


def test_active_session_and_hourly_limits_preserve_idempotent_retries(
    assessment_store, monkeypatch
):
    monkeypatch.setattr(a, "STARTS_PER_HOUR", 2)
    first = a.start("owner-a", "cet4", "start-one")
    with pytest.raises(a.AssessmentError) as active:
        a.start("owner-a", "cet4", "start-two")
    assert active.value.status == 409
    assert a.start("owner-a", "cet4", "start-one")["id"] == first["id"]
    finish("owner-a", first, correct=False)
    second = a.start("owner-a", "cet4", "start-two")
    finish("owner-a", second, correct=False)
    with pytest.raises(a.AssessmentError) as limited:
        a.start("owner-a", "cet4", "start-three")
    assert limited.value.status == 429
    assert a.start("owner-a", "cet4", "start-two")["status"] == "completed"


def test_active_and_completed_ttl_cleanup(assessment_store, monkeypatch):
    now = [a.time.time()]
    monkeypatch.setattr(a, "time", SimpleNamespace(time=lambda: now[0]))
    expired = a.start("owner-a", "cet4", "active-expire")
    now[0] += a.ACTIVE_TTL + 1
    with pytest.raises(a.AssessmentError) as missing:
        a.get("owner-a", expired["id"])
    assert missing.value.status == 404
    state = finish("owner-a", a.start("owner-a", "cet4", "new-after-ttl"))
    assert a.memory("owner-a", "cet4")["verified_count"] == 6
    now[0] += a.RETENTION_TTL + 1
    assert a.latest("owner-a", "cet4")["assessment"] is None
    assert a.memory("owner-a", "cet4")["verified_count"] == 0
    with pytest.raises(a.AssessmentError):
        a.get("owner-a", state["id"])


def test_global_capacity_bounds_rotating_owners_and_anonymous_reads_are_storage_free(
    assessment_store, monkeypatch
):
    monkeypatch.setattr(a, "MAX_OWNERS", 1)
    for index in range(10):
        assert a.memory(f"reader-{index}", "cet4")["verified_count"] == 0
    with a.database() as db:
        assert db.execute("SELECT count(*) FROM assessment_preferences").fetchone()[0] == 0
    a.start("owner-a", "cet4", "start-owner-a")
    with pytest.raises(a.AssessmentError) as capacity:
        a.start("owner-b", "cet4", "start-owner-b")
    assert capacity.value.status == 503
    with pytest.raises(a.AssessmentError):
        a.update_memory("owner-b", "cet4", enabled=False)
    monkeypatch.setattr(a, "MAX_OWNERS", 10)
    monkeypatch.setattr(a, "MAX_TOTAL_SESSIONS", 1)
    with pytest.raises(a.AssessmentError) as sessions_full:
        a.start("owner-b", "cet4", "start-owner-b")
    assert sessions_full.value.status == 503


def test_owner_history_remains_bounded(assessment_store, monkeypatch):
    monkeypatch.setattr(a, "MAX_OWNER_HISTORY", 3)
    for index in range(5):
        finish("owner-a", a.start("owner-a", "cet4", f"history-{index}"), correct=False)
    with a.database() as db:
        assert (
            db.execute("SELECT count(*) FROM assessments WHERE owner='owner-a'").fetchone()[0] <= 3
        )
