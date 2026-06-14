"""List tables and profile schema/stats."""
import logging
from typing import Any
from datetime import datetime, timezone

from app.utils.json_utils import json_safe

import sqlalchemy as sa
from sqlalchemy import text, inspect
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine

from app.core.config import settings
from app.schemas.table import (
    ColumnInfo,
    ColumnStats,
    TableStats,
    TableListItem,
    TableListResponse,
    TableDetailResponse,
)

logger = logging.getLogger(__name__)

_engine_cache: dict[str, AsyncEngine] = {}

# App metadata tables stored in the same database as the demo dataset.
APP_METADATA_TABLES = frozenset({
    "alembic_version",
    "data_sources",
    "table_metadata",
    "quality_rules",
    "validation_runs",
    "validation_results",
})


def normalize_connection_string(connection_string: str) -> str:
    """Replace localhost with the postgres service name in Docker."""
    normalized = connection_string.strip()
    docker_host_aliases = (
        "@localhost:",
        "@127.0.0.1:",
        "@0.0.0.0:",
    )
    for alias in docker_host_aliases:
        if alias in normalized:
            normalized = normalized.replace(alias, "@postgres:")
    return normalized


def _get_async_url(connection_string: str) -> str:
    normalized = normalize_connection_string(connection_string)
    return normalized.replace(
        "postgresql://", "postgresql+asyncpg://"
    ).replace("postgres://", "postgresql+asyncpg://")


def _get_engine(connection_string: str) -> AsyncEngine:
    async_url = _get_async_url(connection_string)
    if async_url not in _engine_cache:
        _engine_cache[async_url] = create_async_engine(
            async_url,
            pool_size=3,
            max_overflow=5,
            pool_pre_ping=True,
            connect_args={"command_timeout": 30},
        )
    return _engine_cache[async_url]


async def test_connection(connection_string: str) -> tuple[bool, str, int]:
    """Returns (success, message, table_count)."""
    try:
        engine = _get_engine(connection_string)
        async with engine.connect() as conn:
            result = await conn.execute(text(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
            ))
            count = result.scalar() or 0
            return True, "Connection successful", int(count)
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        return False, str(e)[:200], 0


async def list_tables(connection_string: str, data_source_id: str) -> TableListResponse:
    engine = _get_engine(connection_string)
    async with engine.connect() as conn:
        result = await conn.execute(text("""
            SELECT 
                t.table_name,
                t.table_schema,
                s.n_live_tup::int as row_count,
                (SELECT count(*) FROM information_schema.columns c 
                 WHERE c.table_name = t.table_name AND c.table_schema = t.table_schema)::int as column_count
            FROM information_schema.tables t
            LEFT JOIN pg_stat_user_tables s ON s.relname = t.table_name
            WHERE t.table_schema = 'public'
              AND t.table_type = 'BASE TABLE'
              AND t.table_name NOT IN ('alembic_version', 'data_sources', 'table_metadata',
                                       'quality_rules', 'validation_runs', 'validation_results')
            ORDER BY t.table_name
        """))
        rows = result.mappings().all()

    tables = [
        TableListItem(
            table_name=row["table_name"],
            schema_name=row["table_schema"],
            row_count=row["row_count"],
            column_count=row["column_count"],
        )
        for row in rows
    ]
    return TableListResponse(data_source_id=data_source_id, tables=tables, total=len(tables))


async def get_table_detail(
    connection_string: str,
    data_source_id: str,
    table_name: str,
    schema_name: str = "public",
) -> TableDetailResponse:
    engine = _get_engine(connection_string)

    async with engine.connect() as conn:
        columns = await _get_columns(conn, table_name, schema_name)
        row_count = await _get_row_count(conn, table_name, schema_name)
        sample_rows = await _get_sample_rows(conn, table_name, schema_name, limit=settings.MAX_SAMPLE_ROWS)
        col_stats = await _get_column_stats(conn, table_name, schema_name, columns, sample_rows)

    stats = TableStats(
        row_count=row_count,
        column_count=len(columns),
        column_stats=col_stats,
    )

    return TableDetailResponse(
        data_source_id=data_source_id,
        table_name=table_name,
        schema_name=schema_name,
        columns=columns,
        stats=stats,
        sample_rows=sample_rows[:20],
        last_profiled_at=datetime.now(timezone.utc),
    )


async def _get_columns(conn, table_name: str, schema_name: str) -> list[ColumnInfo]:
    result = await conn.execute(text("""
        SELECT 
            c.column_name,
            c.data_type,
            c.is_nullable,
            c.column_default,
            CASE WHEN pk.column_name IS NOT NULL THEN true ELSE false END as is_primary_key,
            fk.foreign_table_name,
            fk.foreign_column_name
        FROM information_schema.columns c
        LEFT JOIN (
            SELECT ku.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage ku ON tc.constraint_name = ku.constraint_name
            WHERE tc.table_name = :table AND tc.table_schema = :schema AND tc.constraint_type = 'PRIMARY KEY'
        ) pk ON pk.column_name = c.column_name
        LEFT JOIN (
            SELECT 
                kcu.column_name,
                ccu.table_name AS foreign_table_name,
                ccu.column_name AS foreign_column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name = tc.constraint_name
            WHERE tc.table_name = :table AND tc.table_schema = :schema AND tc.constraint_type = 'FOREIGN KEY'
        ) fk ON fk.column_name = c.column_name
        WHERE c.table_name = :table AND c.table_schema = :schema
        ORDER BY c.ordinal_position
    """), {"table": table_name, "schema": schema_name})

    rows = result.mappings().all()
    columns = []
    for row in rows:
        semantic_type = _infer_semantic_type(row["column_name"], row["data_type"])
        fk_ref = None
        if row["foreign_table_name"]:
            fk_ref = f"{row['foreign_table_name']}.{row['foreign_column_name']}"
        columns.append(ColumnInfo(
            name=row["column_name"],
            data_type=row["data_type"],
            nullable=row["is_nullable"] == "YES",
            primary_key=row["is_primary_key"],
            foreign_key=fk_ref,
            default=row["column_default"],
            semantic_type=semantic_type,
        ))
    return columns


async def _get_row_count(conn, table_name: str, schema_name: str) -> int:
    result = await conn.execute(
        text(f'SELECT count(*) FROM "{schema_name}"."{table_name}"')
    )
    return result.scalar() or 0


async def _get_sample_rows(
    conn, table_name: str, schema_name: str, limit: int = 100
) -> list[dict[str, Any]]:
    result = await conn.execute(
        text(f'SELECT * FROM "{schema_name}"."{table_name}" LIMIT :limit'),
        {"limit": limit},
    )
    rows = result.mappings().all()
    return [_serialize_row(dict(row)) for row in rows]


async def _get_column_stats(
    conn,
    table_name: str,
    schema_name: str,
    columns: list[ColumnInfo],
    sample_rows: list[dict[str, Any]],
) -> list[ColumnStats]:
    stats = []
    total = len(sample_rows)
    if total == 0:
        return stats

    for col in columns:
        col_name = col.name
        values = [row.get(col_name) for row in sample_rows]
        null_count = sum(1 for v in values if v is None)
        non_null_values = [v for v in values if v is not None]
        distinct_count = len(set(str(v) for v in non_null_values))

        numeric_values = []
        if col.data_type in ("integer", "bigint", "numeric", "real", "double precision", "smallint"):
            numeric_values = []
            for v in non_null_values:
                try:
                    numeric_values.append(float(v))
                except (TypeError, ValueError):
                    continue

        sample_display = list(set(str(v) for v in non_null_values[:20]))[:10]

        stats.append(ColumnStats(
            column_name=col_name,
            null_count=null_count,
            null_percent=round(null_count / total * 100, 2) if total > 0 else 0,
            distinct_count=distinct_count,
            distinct_percent=round(distinct_count / total * 100, 2) if total > 0 else 0,
            min_value=min(numeric_values) if numeric_values else None,
            max_value=max(numeric_values) if numeric_values else None,
            mean_value=round(sum(numeric_values) / len(numeric_values), 4) if numeric_values else None,
            sample_values=sample_display,
        ))

    return stats


def _infer_semantic_type(column_name: str, data_type: str) -> str | None:
    name = column_name.lower()
    if "email" in name:
        return "email"
    if "phone" in name or "mobile" in name:
        return "phone"
    if name.endswith("_url") or name == "url" or name == "website":
        return "url"
    if name == "id" or name.endswith("_id") or name.endswith("_uuid"):
        return "identifier"
    if "created_at" in name or "updated_at" in name or "timestamp" in name:
        return "timestamp"
    if any(kw in name for kw in ["price", "cost", "amount", "salary", "revenue", "balance"]):
        return "currency"
    if any(kw in name for kw in ["status", "state", "type", "category", "role"]):
        return "enum"
    if "percent" in name or "rate" in name or "ratio" in name:
        return "percentage"
    return None


def _serialize_row(row: dict[str, Any]) -> dict[str, Any]:
    """Make a row JSON-serializable."""
    return json_safe(dict(row))
