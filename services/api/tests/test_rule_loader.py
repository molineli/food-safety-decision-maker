from __future__ import annotations

from pathlib import Path

import pytest

from app.rule_engine.loader import RuleLoadError, load_rules


REPO_ROOT = Path(__file__).resolve().parents[3]


def test_sample_rules_load_in_production_mode() -> None:
    rules = load_rules(REPO_ROOT / "data" / "rules")

    assert len(rules) == 5
    assert all(rule.is_production_ready for rule in rules)


def test_pending_rule_is_valid_but_not_loaded_for_production(tmp_path: Path) -> None:
    rules_file = tmp_path / "rules.yaml"
    rules_file.write_text(
        """
id: pending_candidate
version: "1.0.0"
status: pending
review_status: pending
scenario: leftover_food
priority: 10
conditions:
  all:
    - field: duration_hours
      operator: greater_than
      value: 2
decision:
  risk_level: 2
  risk_label: "谨慎食用 / 需要补充信息"
  decision: "候选规则不进入生产判断。"
  suggestions:
    - "等待人工审核。"
reason:
  code: pending_candidate
  message: "Pending candidate."
evidence:
  - source_id: source
    title: Source
    source_type: guidance
    summary: Summary.
    url: null
review:
  reviewer: pending
  reviewed_at: "2026-05-07"
  notes: "Pending candidate."
tests:
  - name: pending_case
    input:
      duration_hours: 3
    expected:
      matched: true
      risk_level: 2
""",
        encoding="utf-8",
    )

    assert load_rules(tmp_path, production=True) == []
    assert len(load_rules(tmp_path, production=False)) == 1


def test_invalid_rule_reports_file_context(tmp_path: Path) -> None:
    rules_file = tmp_path / "bad.yaml"
    rules_file.write_text(
        """
id: bad_rule
version: "1.0.0"
status: active
review_status: reviewed
scenario: leftover_food
priority: 10
""",
        encoding="utf-8",
    )

    with pytest.raises(RuleLoadError) as exc_info:
        load_rules(tmp_path)

    message = str(exc_info.value)
    assert str(rules_file) in message
    assert "conditions" in message


def test_missing_rules_directory_fails() -> None:
    with pytest.raises(RuleLoadError) as exc_info:
        load_rules(REPO_ROOT / "data" / "missing_rules")

    assert "does not exist" in str(exc_info.value)
