from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from app.schemas.rule import RuleSchema


class RuleLoadError(ValueError):
    """Raised when a rule file cannot be parsed or validated."""


def load_rules(rules_dir: str | Path, production: bool = True) -> list[RuleSchema]:
    rules_path = Path(rules_dir)
    if not rules_path.exists():
        raise RuleLoadError(f"Rules directory does not exist: {rules_path}")
    if not rules_path.is_dir():
        raise RuleLoadError(f"Rules path is not a directory: {rules_path}")

    loaded_rules: list[RuleSchema] = []
    for rule_file in sorted(_iter_yaml_files(rules_path)):
        loaded_rules.extend(_load_rule_file(rule_file))

    if production:
        return [rule for rule in loaded_rules if rule.is_production_ready]
    return loaded_rules


def _iter_yaml_files(rules_path: Path) -> list[Path]:
    return [path for path in rules_path.rglob("*") if path.suffix.lower() in {".yaml", ".yml"}]


def _load_rule_file(rule_file: Path) -> list[RuleSchema]:
    try:
        raw_content = yaml.safe_load(rule_file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise RuleLoadError(f"Invalid YAML in {rule_file}: {exc}") from exc
    except OSError as exc:
        raise RuleLoadError(f"Cannot read rule file {rule_file}: {exc}") from exc

    if raw_content is None:
        raise RuleLoadError(f"Rule file is empty: {rule_file}")

    raw_rules = _normalize_rule_document(raw_content, rule_file)
    rules: list[RuleSchema] = []
    for index, raw_rule in enumerate(raw_rules):
        try:
            rules.append(RuleSchema.model_validate(raw_rule))
        except ValidationError as exc:
            location = f"{rule_file}[{index}]"
            raise RuleLoadError(f"Invalid rule at {location}: {exc}") from exc
    return rules


def _normalize_rule_document(raw_content: Any, rule_file: Path) -> list[dict[str, Any]]:
    if isinstance(raw_content, list):
        raw_rules = raw_content
    elif isinstance(raw_content, dict) and isinstance(raw_content.get("rules"), list):
        raw_rules = raw_content["rules"]
    elif isinstance(raw_content, dict):
        raw_rules = [raw_content]
    else:
        raise RuleLoadError(f"Rule file must contain a rule object or list: {rule_file}")

    for index, raw_rule in enumerate(raw_rules):
        if not isinstance(raw_rule, dict):
            raise RuleLoadError(f"Rule entry must be an object: {rule_file}[{index}]")
    return raw_rules
