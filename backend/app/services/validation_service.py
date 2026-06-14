"""Run validations against live table data."""
import asyncio
import logging
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.schemas.validation import ValidationSummary
from app.models.quality_rule import QualityRule
from app.services.rule_evaluator import evaluate_rules
from app.services.table_service import normalize_connection_string

logger = logging.getLogger(__name__)


def _quote_ident(identifier: str) -> str:
    # Escape double quotes for PostgreSQL identifiers.
    return '"' + identifier.replace('"', '""') + '"'


async def _fetch_table_as_dataframe(connection_string: str, table_name: str) -> pd.DataFrame:
    connection_string = normalize_connection_string(connection_string)
    async_url = connection_string.replace(
        "postgresql://", "postgresql+asyncpg://"
    ).replace("postgres://", "postgresql+asyncpg://")

    engine = create_async_engine(async_url, pool_pre_ping=True)
    try:
        async with engine.connect() as conn:
            quoted_table_name = _quote_ident(table_name)
            result = await conn.execute(text(f"SELECT * FROM {quoted_table_name} LIMIT 50000"))
            rows = result.mappings().all()
            return pd.DataFrame([dict(r) for r in rows])
    finally:
        await engine.dispose()


def _run_validation_sync(df: pd.DataFrame, rules: list[QualityRule]) -> list[dict[str, Any]]:
    return evaluate_rules(df, rules)


async def run_validation(
    connection_string: str,
    table_name: str,
    rules: list[QualityRule],
) -> tuple[list[dict[str, Any]], ValidationSummary]:
    if not rules:
        summary = ValidationSummary(
            total_rules=0,
            passed_rules=0,
            failed_rules=0,
            success_rate=100.0,
            failed_columns=[],
            critical_failures=[],
        )
        return [], summary

    df = await _fetch_table_as_dataframe(connection_string, table_name)

    loop = asyncio.get_running_loop()
    results = await loop.run_in_executor(None, _run_validation_sync, df, rules)

    passed = sum(1 for r in results if r.get("success"))
    failed = len(results) - passed
    success_rate = round(passed / len(results) * 100, 2) if results else 100.0

    failed_columns = list({
        r.get("column_name", "table-level")
        for r in results
        if not r.get("success") and r.get("column_name")
    })

    critical_failures = [
        {
            "rule_id": r["quality_rule_id"],
            "unexpected_count": r.get("unexpected_count"),
            "unexpected_percent": r.get("unexpected_percent"),
        }
        for r in results
        if not r.get("success") and (r.get("unexpected_percent") or 0) > 10
    ]

    summary = ValidationSummary(
        total_rules=len(results),
        passed_rules=passed,
        failed_rules=failed,
        success_rate=success_rate,
        failed_columns=failed_columns,
        critical_failures=critical_failures,
    )

    return results, summary
