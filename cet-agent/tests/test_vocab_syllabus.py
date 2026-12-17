from backend.vocab.syllabus import aliases, coverage, syllabus


def test_optional_and_variant_spellings():
    assert aliases("colo(u)r") == {"color", "colour"}
    assert aliases("center/-tre") == {"center", "centre"}
    assert aliases("check2/cheque") == {"check", "cheque"}


def test_coverage_maps_only_recorded_headwords_and_preserves_official_total():
    data = syllabus()
    assert data["published_total"] == 5418
    assert len(data["entries"]) == 5377
    empty = coverage(set(), {"abandon"}, "cet4")
    assert empty["mastered"] == 0
    assert empty["total"] == 5418
    known = coverage({"abandon", "fakeoutsideword"}, {"abandon"}, "cet6")
    assert known["mastered"] == 1
    assert known["scope"] == "cet4_and_cet6"
    assert known["matched_catalog"] == 1


def test_spelling_variants_do_not_double_count_one_entry():
    assert coverage({"color", "colour"}, set(), "cet4")["mastered"] == 1
