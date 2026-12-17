import json
from types import SimpleNamespace

from backend.reading.history import attempt_units


def attempt(passage=None):
    return SimpleNamespace(exercise_id=1, payload_json=json.dumps({"passage_index": passage}),
                           result_json=json.dumps({"exercise_type": "careful_reading"}))


def test_independent_passages_do_not_count_as_repeats_of_each_other():
    assert not attempt_units(attempt(1)) & attempt_units(attempt(2))
    assert attempt_units(attempt(2)) & attempt_units(attempt(2))


def test_legacy_full_attempt_covers_both_passages():
    assert attempt_units(attempt()) == attempt_units(attempt(1)) | attempt_units(attempt(2))
