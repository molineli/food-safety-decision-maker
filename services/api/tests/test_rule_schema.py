from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.rule import RuleSchema


def valid_rule_payload() -> dict:
    return {
        "id": "test_rule",
        "version": "1.0.0",
        "status": "active",
        "review_status": "reviewed",
        "scenario": "leftover_food",
        "priority": 10,
        "conditions": {"all": [{"field": "duration_hours", "operator": "greater_than", "value": 2}]},
        "decision": {
            "risk_level": 3,
            "risk_label": "不建议食用",
            "decision": "不建议继续食用。",
            "suggestions": ["丢弃。"],
        },
        "reason": {"code": "test_reason", "message": "Test reason."},
        "evidence": [
            {
                "source_id": "test_source",
                "title": "Test source",
                "source_type": "guidance",
                "summary": "Test summary.",
                "url": None,
            }
        ],
        "review": {
            "reviewer": "tester",
            "reviewed_at": "2026-05-07",
            "notes": "Test review.",
        },
        "tests": [
            {
                "name": "test_case",
                "input": {"duration_hours": 3},
                "expected": {"matched": True, "risk_level": 3},
            }
        ],
    }


def test_valid_rule_payload_passes_schema_validation() -> None:
    rule = RuleSchema.model_validate(valid_rule_payload())

    assert rule.id == "test_rule"
    assert rule.is_production_ready is True


def test_missing_required_field_fails_validation() -> None:
    payload = valid_rule_payload()
    payload.pop("conditions")

    with pytest.raises(ValidationError) as exc_info:
        RuleSchema.model_validate(payload)

    assert "conditions" in str(exc_info.value)


def test_invalid_status_fails_validation() -> None:
    payload = valid_rule_payload()
    payload["status"] = "approved"

    with pytest.raises(ValidationError) as exc_info:
        RuleSchema.model_validate(payload)

    assert "status" in str(exc_info.value)


def test_empty_tests_fail_validation() -> None:
    payload = valid_rule_payload()
    payload["tests"] = []

    with pytest.raises(ValidationError) as exc_info:
        RuleSchema.model_validate(payload)

    assert "tests" in str(exc_info.value)


def test_pending_rule_cannot_be_marked_reviewed() -> None:
    payload = valid_rule_payload()
    payload["status"] = "pending"
    payload["review_status"] = "reviewed"

    with pytest.raises(ValidationError) as exc_info:
        RuleSchema.model_validate(payload)

    assert "pending rules cannot have review_status=reviewed" in str(exc_info.value)
