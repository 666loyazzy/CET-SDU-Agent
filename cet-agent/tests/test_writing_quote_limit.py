import pytest
from pydantic import ValidationError

from backend.writing.schemas import Evidence, EvidenceReport


def _evidence(quote):
    return {
        "quote": quote, "category": "grammar", "polarity": "limits",
        "severity": "minor", "explanation": "Check verb agreement.",
    }


@pytest.mark.parametrize("length", [1, 499, 500, 501, 2000])
def test_report_accepts_long_quotes_without_losing_other_evidence(length):
    quote = "文" * length
    report = EvidenceReport.model_validate({
        "agent": "language", "summary": "Review",
        "findings": [_evidence(quote), _evidence("another quote")],
    })
    assert report.findings[0].quote == quote[:500]
    assert report.findings[1].quote == "another quote"


@pytest.mark.parametrize("quote", ["", None, 123, []])
def test_invalid_quotes_still_fail_validation(quote):
    with pytest.raises(ValidationError):
        Evidence.model_validate(_evidence(quote))
