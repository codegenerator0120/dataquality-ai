"""Evaluate rules with pandas."""
from __future__ import annotations

import re
from typing import Any

import pandas as pd

from app.models.quality_rule import QualityRule


def evaluate_rules(df: pd.DataFrame, rules: list[QualityRule]) -> list[dict[str, Any]]:
    results = []
    for rule in rules:
        try:
            results.append(_evaluate_single_rule(df, rule))
        except Exception as exc:
            results.append(_failure(rule.id, str(exc)[:300]))
    return results


def _evaluate_single_rule(df: pd.DataFrame, rule: QualityRule) -> dict[str, Any]:
    exp_type = rule.expectation_type
    kwargs = dict(rule.expectation_kwargs or {})
    column = rule.column_name or kwargs.get("column")

    if exp_type == "expect_table_row_count_to_be_between":
        return _check_row_count(df, rule.id, kwargs)
    if exp_type == "expect_column_to_exist":
        return _check_column_exists(df, rule.id, column)
    if column is None or column not in df.columns:
        return _failure(rule.id, f"Column '{column}' not found in table")

    if exp_type == "expect_column_values_to_not_be_null":
        return _check_not_null(df, rule.id, column)
    if exp_type == "expect_column_values_to_be_unique":
        return _check_unique(df, rule.id, column)
    if exp_type == "expect_column_values_to_be_between":
        return _check_between(df, rule.id, column, kwargs)
    if exp_type == "expect_column_values_to_match_regex":
        return _check_regex(df, rule.id, column, kwargs.get("regex", ""))
    if exp_type == "expect_column_values_to_be_in_set":
        return _check_in_set(df, rule.id, column, kwargs.get("value_set", []))
    if exp_type == "expect_column_value_lengths_to_be_between":
        return _check_length_between(df, rule.id, column, kwargs)

    return _failure(rule.id, f"Unsupported expectation type: {exp_type}")


def _result(rule_id: str, success: bool, unexpected_count: int, total: int, extras: dict | None = None) -> dict[str, Any]:
    pct = round((unexpected_count / total) * 100, 2) if total else 0.0
    payload = {
        "quality_rule_id": rule_id,
        "success": success,
        "observed_value": None,
        "unexpected_count": unexpected_count,
        "unexpected_percent": pct,
        "unexpected_values": [],
        "result_detail": None,
        "error_message": None,
    }
    if extras:
        payload.update(extras)
    return payload


def _failure(rule_id: str, message: str) -> dict[str, Any]:
    return {
        "quality_rule_id": rule_id,
        "success": False,
        "observed_value": None,
        "unexpected_count": None,
        "unexpected_percent": None,
        "unexpected_values": [],
        "result_detail": None,
        "error_message": message,
    }


def _check_row_count(df: pd.DataFrame, rule_id: str, kwargs: dict) -> dict[str, Any]:
    count = len(df)
    min_value = kwargs.get("min_value", 0)
    max_value = kwargs.get("max_value")
    success = count >= min_value and (max_value is None or count <= max_value)
    unexpected = 0 if success else 1
    return _result(rule_id, success, unexpected, 1, {"observed_value": count})


def _check_column_exists(df: pd.DataFrame, rule_id: str, column: str | None) -> dict[str, Any]:
    success = column in df.columns if column else False
    return _result(rule_id, success, 0 if success else 1, 1, {"observed_value": column})


def _check_not_null(df: pd.DataFrame, rule_id: str, column: str) -> dict[str, Any]:
    series = df[column]
    unexpected = int(series.isna().sum())
    total = len(series)
    return _result(rule_id, unexpected == 0, unexpected, total)


def _check_unique(df: pd.DataFrame, rule_id: str, column: str) -> dict[str, Any]:
    series = df[column].dropna()
    if series.empty:
        return _result(rule_id, True, 0, 0)
    duplicated = series.duplicated(keep=False)
    unexpected = int(duplicated.sum())
    total = len(series)
    sample = series[duplicated].astype(str).head(5).tolist()
    return _result(rule_id, unexpected == 0, unexpected, total, {"unexpected_values": sample})


def _check_between(df: pd.DataFrame, rule_id: str, column: str, kwargs: dict) -> dict[str, Any]:
    series = pd.to_numeric(df[column], errors="coerce")
    min_value = kwargs.get("min_value")
    max_value = kwargs.get("max_value")
    valid = series.dropna()
    if valid.empty:
        return _result(rule_id, False, 1, max(len(series), 1))

    mask = pd.Series(True, index=valid.index)
    if min_value is not None:
        mask &= valid >= float(min_value)
    if max_value is not None:
        mask &= valid <= float(max_value)
    unexpected = int((~mask).sum())
    return _result(rule_id, unexpected == 0, unexpected, len(valid), {"observed_value": float(valid.mean())})


def _check_regex(df: pd.DataFrame, rule_id: str, column: str, pattern: str) -> dict[str, Any]:
    series = df[column].dropna().astype(str)
    if series.empty:
        return _result(rule_id, True, 0, 0)
    matches = series.str.match(pattern) | series.str.fullmatch(pattern, na=False)
    unexpected = int((~matches).sum())
    sample = series[~matches].head(5).tolist()
    return _result(rule_id, unexpected == 0, unexpected, len(series), {"unexpected_values": sample})


def _check_in_set(df: pd.DataFrame, rule_id: str, column: str, value_set: list) -> dict[str, Any]:
    allowed = {str(v) for v in value_set}
    series = df[column].dropna().astype(str)
    if series.empty:
        return _result(rule_id, True, 0, 0)
    unexpected_mask = ~series.isin(allowed)
    unexpected = int(unexpected_mask.sum())
    sample = series[unexpected_mask].head(5).tolist()
    return _result(rule_id, unexpected == 0, unexpected, len(series), {"unexpected_values": sample})


def _check_length_between(df: pd.DataFrame, rule_id: str, column: str, kwargs: dict) -> dict[str, Any]:
    series = df[column].dropna().astype(str)
    min_len = kwargs.get("min_value", 0)
    max_len = kwargs.get("max_value")
    lengths = series.str.len()
    mask = lengths >= min_len
    if max_len is not None:
        mask &= lengths <= max_len
    unexpected = int((~mask).sum())
    return _result(rule_id, unexpected == 0, unexpected, len(series))
