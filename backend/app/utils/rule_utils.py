"""Rule deduplication helpers."""
from __future__ import annotations

import json
from typing import Any

from app.models.quality_rule import QualityRule
from app.schemas.rule import AIGeneratedRule


def _resolved_column(column_name: str | None, kwargs: dict[str, Any] | None) -> str | None:
    if column_name:
        return column_name
    kwargs = kwargs or {}
    column = kwargs.get("column")
    return str(column) if column is not None else None


def _normalize_kwargs(kwargs: dict[str, Any] | None) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for key, value in sorted((kwargs or {}).items()):
        if key == "column":
            continue
        if key == "value_set" and isinstance(value, list):
            normalized[key] = sorted(str(v) for v in value)
        else:
            normalized[key] = value
    return normalized


def rule_fingerprint(
    column_name: str | None,
    expectation_type: str,
    expectation_kwargs: dict[str, Any] | None,
) -> str:
    payload = {
        "column": _resolved_column(column_name, expectation_kwargs),
        "expectation_type": expectation_type,
        "kwargs": _normalize_kwargs(expectation_kwargs),
    }
    return json.dumps(payload, sort_keys=True, default=str)


def rules_are_equivalent(existing: QualityRule, incoming: AIGeneratedRule) -> bool:
    return rule_fingerprint(
        existing.column_name,
        existing.expectation_type,
        existing.expectation_kwargs,
    ) == rule_fingerprint(
        incoming.column_name,
        incoming.expectation_type,
        incoming.expectation_kwargs,
    )
