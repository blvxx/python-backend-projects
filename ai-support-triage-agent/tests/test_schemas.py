import pytest
from pydantic import ValidationError

from src.schemas import Category, Severity, SupportTriageResult


def valid_result(**overrides):
    payload = {
        "severity": Severity.HIGH,
        "category": Category.AVAILABILITY,
        "summary": "The upstream service may be unavailable.",
        "root_cause_hypotheses": ["The upstream listener may not be accepting connections."],
        "read_only_checks": [
            "Inspect recent Nginx error-log entries for the failing upstream address and port."
        ],
        "customer_reply_draft": "We are investigating the upstream connectivity issue.",
        "escalation_required": False,
        "confidence": 0.9,
        "evidence_ids": ["KB-NGINX-502"],
    }
    payload.update(overrides)
    return payload


@pytest.mark.parametrize("confidence", [-0.01, 1.01, 2.0])
def test_confidence_must_be_between_zero_and_one(confidence):
    with pytest.raises(ValidationError):
        SupportTriageResult(**valid_result(confidence=confidence))


@pytest.mark.parametrize("confidence", [0.0, 0.65, 1.0])
def test_confidence_accepts_inclusive_boundaries(confidence):
    result = SupportTriageResult(**valid_result(confidence=confidence))
    assert result.confidence == confidence


def test_structured_text_fields_are_bounded():
    with pytest.raises(ValidationError):
        SupportTriageResult(**valid_result(summary="x" * 1201))
    with pytest.raises(ValidationError):
        SupportTriageResult(**valid_result(customer_reply_draft="x" * 1601))


def test_structured_lists_are_bounded():
    with pytest.raises(ValidationError):
        SupportTriageResult(**valid_result(root_cause_hypotheses=["hypothesis"] * 9))
    with pytest.raises(ValidationError):
        SupportTriageResult(**valid_result(read_only_checks=["check"] * 25))
    with pytest.raises(ValidationError):
        SupportTriageResult(**valid_result(evidence_ids=["KB-NGINX-502"] * 9))
