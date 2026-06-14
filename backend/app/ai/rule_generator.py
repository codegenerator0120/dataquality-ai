"""Generate rules from table metadata via OpenAI, with a deterministic fallback."""
import json
import logging
import re
from typing import Any

from app.ai.client import call_structured
from app.ai.prompts import (
    RULE_GENERATION_SYSTEM_PROMPT,
    RULE_GENERATION_USER_TEMPLATE,
    RULE_GENERATION_RESPONSE_SCHEMA,
    NL_TO_RULE_SYSTEM_PROMPT,
    NL_TO_RULE_USER_TEMPLATE,
    NL_RULE_RESPONSE_SCHEMA,
    SUPPORTED_EXPECTATION_TYPES,
)
from app.schemas.rule import AIGeneratedRule

logger = logging.getLogger(__name__)

EMAIL_REGEX = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
PHONE_REGEX = r"^\+?[\d\s\-\(\)]{7,20}$"
URL_REGEX = r"^https?://.+"
UUID_REGEX = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"


async def generate_rules_from_metadata(
    table_name: str,
    columns: list[dict[str, Any]],
    stats: dict[str, Any],
    sample_rows: list[dict[str, Any]],
    max_rules: int = 20,
) -> list[AIGeneratedRule]:
    """Call OpenAI; fall back to deterministic rules on failure."""
    sample = sample_rows[:10]
    stats_json = json.dumps(stats, indent=2, default=str)
    sample_json = json.dumps(sample, indent=2, default=str)

    user_prompt = RULE_GENERATION_USER_TEMPLATE.format(
        table_name=table_name,
        row_count=stats.get("row_count", len(sample_rows)),
        columns_summary=_build_columns_summary(columns, stats),
        stats_json=stats_json,
        sample_count=len(sample),
        sample_json=sample_json,
        max_rules=max_rules,
    )

    try:
        response = await call_structured(
            system_prompt=RULE_GENERATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_schema=RULE_GENERATION_RESPONSE_SCHEMA,
            temperature=0.1,
        )

        raw_rules = response.get("rules", [])
        validated_rules = []
        column_names = {col["name"] for col in columns}
        seen_fingerprints: set[str] = set()

        for raw in raw_rules:
            normalized = _normalize_ai_rule(raw, column_names)
            if normalized is None:
                continue
            fingerprint = f"{normalized['column_name']}:{normalized['expectation_type']}"
            if fingerprint in seen_fingerprints:
                continue
            seen_fingerprints.add(fingerprint)

            try:
                rule = AIGeneratedRule(**normalized)
                validated_rules.append(rule)
            except Exception as e:
                logger.warning(f"Skipping invalid rule: {e}")

        if not validated_rules:
            logger.warning("No valid rules from model, using deterministic fallback")
            validated_rules = _generate_deterministic_rules(table_name, columns, stats)

        return validated_rules

    except Exception as e:
        logger.error(f"Rule generation failed: {e}, using deterministic fallback")
        return _generate_deterministic_rules(table_name, columns, stats)


async def parse_natural_language_rule(
    natural_language: str,
    table_name: str,
    columns: list[dict[str, Any]],
) -> AIGeneratedRule:
    """Parse a natural-language rule into a structured expectation."""
    user_prompt = NL_TO_RULE_USER_TEMPLATE.format(
        table_name=table_name,
        columns_detail=_build_columns_detail(columns),
        natural_language=natural_language,
    )

    try:
        response = await call_structured(
            system_prompt=NL_TO_RULE_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_schema=NL_RULE_RESPONSE_SCHEMA,
            temperature=0.0,
        )

        column_names = {col["name"] for col in columns}
        col_name = response.get("column_name")
        if col_name and col_name not in column_names:
            closest = _find_closest_column(col_name, list(column_names))
            if closest:
                logger.info(f"Corrected column name '{col_name}' to '{closest}'")
                response["column_name"] = closest
            else:
                resolved = _resolve_column_from_text(natural_language, columns)
                if resolved:
                    logger.info(f"Resolved column from NL text: '{resolved}'")
                    response["column_name"] = resolved
                else:
                    response["column_name"] = None

        normalized = _normalize_ai_rule(response, column_names)
        if normalized is None:
            raise ValueError("Model returned an invalid or unsupported rule")

        return AIGeneratedRule(**normalized)
    except Exception as exc:
        logger.warning("NL parsing failed: %s, using deterministic parser", exc)
        return _parse_natural_language_deterministic(natural_language, columns)


def _build_columns_summary(columns: list[dict[str, Any]], stats: dict[str, Any]) -> str:
    """Schema + stats summary for the generation prompt."""
    col_stats_map = {s["column_name"]: s for s in stats.get("column_stats", [])}
    lines = []
    for col in columns:
        name = col["name"]
        stat = col_stats_map.get(name, {})
        flags = []
        if col.get("primary_key"):
            flags.append("PK")
        if not col.get("nullable", True):
            flags.append("NOT NULL")
        if col.get("foreign_key"):
            flags.append(f"FK→{col['foreign_key']}")
        flag_str = f" [{', '.join(flags)}]" if flags else ""
        null_pct = stat.get("null_percent")
        distinct = stat.get("distinct_count")
        stat_bits = []
        if null_pct is not None:
            stat_bits.append(f"null={null_pct:.1f}%")
        if distinct is not None:
            stat_bits.append(f"distinct={distinct}")
        stat_str = f" ({', '.join(stat_bits)})" if stat_bits else ""
        lines.append(f"- {name}: {col.get('data_type', 'unknown')}{flag_str}{stat_str}")
    return "\n".join(lines)


def _build_columns_detail(columns: list[dict[str, Any]]) -> str:
    """One line per column for the NL prompt."""
    return "\n".join(
        f"- {col['name']} | {col.get('data_type', 'unknown')} | "
        f"nullable={col.get('nullable', True)} | primary_key={col.get('primary_key', False)}"
        for col in columns
    )


def _normalize_ai_rule(raw: dict[str, Any], column_names: set[str]) -> dict[str, Any] | None:
    """Validate output and drop unsupported or low-confidence rules."""
    exp_type = raw.get("expectation_type")
    if exp_type not in SUPPORTED_EXPECTATION_TYPES:
        logger.warning(f"Unsupported expectation '{exp_type}', skipping")
        return None

    confidence = float(raw.get("confidence_score", 0.5))
    if confidence < 0.5:
        logger.warning(f"Rule below confidence threshold ({confidence}), skipping")
        return None

    col_name = raw.get("column_name")
    if col_name and col_name not in column_names:
        logger.warning(f"Unknown column '{col_name}', skipping")
        return None

    kwargs = dict(raw.get("expectation_kwargs") or {})
    if col_name and exp_type != "expect_table_row_count_to_be_between":
        kwargs.setdefault("column", col_name)

    if exp_type == "expect_column_values_to_match_regex" and not kwargs.get("regex"):
        logger.warning("Regex rule missing pattern, skipping")
        return None
    if exp_type == "expect_column_values_to_be_in_set" and not kwargs.get("value_set"):
        logger.warning("in_set rule missing value_set, skipping")
        return None

    try:
        return {
            "column_name": col_name,
            "rule_type": raw["rule_type"],
            "expectation_type": exp_type,
            "expectation_kwargs": kwargs,
            "description": raw["description"],
            "reasoning": raw["reasoning"],
            "confidence_score": confidence,
        }
    except KeyError as exc:
        logger.warning(f"Rule missing required field {exc}, skipping")
        return None


def _find_closest_column(name: str, columns: list[str]) -> str | None:
    """Fuzzy column name match."""
    name_lower = name.lower()
    for col in columns:
        if col.lower() == name_lower or name_lower in col.lower():
            return col
    return None


def _resolve_column_from_text(text: str, columns: list[dict[str, Any]]) -> str | None:
    """Find a column name mentioned in the rule text."""
    text_lower = text.lower()
    text_normalized = re.sub(r"\s+", " ", text_lower.replace("_", " "))
    col_names = [col["name"] for col in columns]
    col_lookup = {col["name"].lower(): col["name"] for col in columns}

    # Prefer longest whole-word column name match.
    best_match: str | None = None
    best_len = 0
    for col in columns:
        name = col["name"]
        variants = {name.lower(), name.lower().replace("_", " ")}
        for variant in variants:
            if not variant:
                continue
            matched = bool(re.search(rf"\b{re.escape(variant)}\b", text_normalized))
            if matched and len(name) > best_len:
                best_match = name
                best_len = len(name)

    if best_match:
        return best_match

    # Short names like id, phone, status.
    for col in sorted(columns, key=lambda c: len(c["name"]), reverse=True):
        name = col["name"]
        spaced = name.lower().replace("_", " ")
        if re.search(rf"\b{re.escape(spaced)}\b", text_normalized):
            return name

    # Common aliases ("user id" → user_id).
    alias_map: list[tuple[str, list[str]]] = [
        ("user id", ["user_id", "customer_id", "employee_id"]),
        ("event name", ["event_name", "name"]),
        ("session id", ["session_id"]),
        ("page url", ["page_url", "url"]),
        ("device type", ["device_type", "type"]),
        ("order number", ["order_number"]),
        ("employee code", ["employee_code"]),
        ("phone number", ["phone", "work_email", "mobile", "telephone"]),
        ("phone", ["phone", "work_email", "mobile", "telephone"]),
        ("email address", ["email", "work_email"]),
        ("email", ["email", "work_email"]),
        ("created at", ["created_at", "signup_date", "placed_at", "occurred_at", "start_date"]),
        ("occurred at", ["occurred_at", "placed_at", "created_at", "signup_date"]),
        ("timestamp", ["created_at", "signup_date", "placed_at", "occurred_at", "start_date"]),
        ("signup date", ["signup_date", "start_date", "created_at"]),
        ("salary", ["salary", "lifetime_value", "total_amount", "amount"]),
        ("lifetime value", ["lifetime_value", "total_amount", "amount", "salary"]),
        ("order status", ["order_status", "status"]),
        ("full name", ["full_name", "name"]),
        ("customer id", ["customer_id", "user_id", "id"]),
    ]
    for phrase, candidates in alias_map:
        if phrase in text_normalized:
            for candidate in candidates:
                if candidate.lower() in col_lookup:
                    return col_lookup[candidate.lower()]

    # Multi-word columns when all parts appear in text.
    for col in sorted(columns, key=lambda c: len(c["name"]), reverse=True):
        parts = [p for p in col["name"].lower().split("_") if len(p) > 2]
        if len(parts) >= 2 and all(re.search(rf"\b{re.escape(part)}\b", text_normalized) for part in parts):
            return col["name"]

    return None


def _parse_natural_language_deterministic(
    natural_language: str,
    columns: list[dict[str, Any]],
) -> AIGeneratedRule:
    """Deterministic NL parser when the API is unavailable."""
    text = natural_language.strip()
    text_lower = text.lower()
    column = _resolve_column_from_text(text, columns)

    if not column:
        available = ", ".join(col["name"] for col in columns[:8])
        sample_col = next(
            (col["name"] for col in columns if col["name"] not in {"id"}),
            columns[0]["name"] if columns else "column_name",
        )
        raise ValueError(
            f"Could not identify a column in your rule. Use a column from this table "
            f"(e.g. {available}). Example: '{sample_col} must not be null'."
        )

    if any(token in text_lower for token in ("unique", "no duplicate", "not duplicate")):
        return AIGeneratedRule(
            column_name=column,
            rule_type="unique",
            expectation_type="expect_column_values_to_be_unique",
            expectation_kwargs={"column": column},
            description=f"{column} must be unique",
            reasoning="Matched uniqueness in text",
            confidence_score=0.75,
        )

    if any(
        token in text_lower
        for token in (
            "not null",
            "non-null",
            "non null",
            "must not be null",
            "not be null",
            "cannot be null",
            "can't be null",
            "required",
            "must not be empty",
            "cannot be empty",
        )
    ):
        return AIGeneratedRule(
            column_name=column,
            rule_type="not_null",
            expectation_type="expect_column_values_to_not_be_null",
            expectation_kwargs={"column": column},
            description=f"{column} must not be null",
            reasoning="Matched not-null in text",
            confidence_score=0.75,
        )

    if "one of" in text_lower or "valid values" in text_lower:
        values_part = text_lower.split("one of", 1)[-1]
        values_part = re.sub(r"^[\s:]+", "", values_part)
        value_set = [v.strip() for v in re.split(r"[,;]", values_part) if v.strip()]
        if value_set:
            return AIGeneratedRule(
                column_name=column,
                rule_type="categorical",
                expectation_type="expect_column_values_to_be_in_set",
                expectation_kwargs={"column": column, "value_set": value_set},
                description=f"{column} must be one of: {', '.join(value_set)}",
                reasoning="Parsed allowed values from text",
                confidence_score=0.7,
            )

    if column.lower().find("email") >= 0 or "email" in text_lower:
        if any(token in text_lower for token in ("valid", "format", "match", "regex", "email")):
            return AIGeneratedRule(
                column_name=column,
                rule_type="regex",
                expectation_type="expect_column_values_to_match_regex",
                expectation_kwargs={"column": column, "regex": EMAIL_REGEX},
                description=f"{column} must be a valid email address",
                reasoning="Email format from column name or text",
                confidence_score=0.75,
            )

    if any(token in text_lower for token in ("timestamp", "date", "datetime")):
        if any(token in text_lower for token in ("valid", "required", "not null", "must not be null", "not be null")):
            return AIGeneratedRule(
                column_name=column,
                rule_type="not_null",
                expectation_type="expect_column_values_to_not_be_null",
                expectation_kwargs={"column": column},
                description=f"{column} must not be null",
                reasoning="Date/timestamp treated as not null",
                confidence_score=0.7,
            )

    gt_match = re.search(r"(?:greater than|more than|at least|>=|above)\s*(\d+(?:\.\d+)?)", text_lower)
    lt_match = re.search(r"(?:less than|at most|<=|below|under)\s*(\d+(?:\.\d+)?)", text_lower)
    if "positive" in text_lower and "non-negative" not in text_lower and "non negative" not in text_lower:
        return AIGeneratedRule(
            column_name=column,
            rule_type="range",
            expectation_type="expect_column_values_to_be_between",
            expectation_kwargs={"column": column, "min_value": 1},
            description=f"{column} must be positive",
            reasoning="Positive number from text",
            confidence_score=0.7,
        )
    if "non-negative" in text_lower or "non negative" in text_lower:
        return AIGeneratedRule(
            column_name=column,
            rule_type="range",
            expectation_type="expect_column_values_to_be_between",
            expectation_kwargs={"column": column, "min_value": 0},
            description=f"{column} must be non-negative",
            reasoning="Positive number from text",
            confidence_score=0.7,
        )
    if gt_match or lt_match:
        kwargs: dict[str, Any] = {"column": column}
        if gt_match and gt_match.lastindex:
            kwargs["min_value"] = float(gt_match.group(1))
        elif gt_match:
            kwargs["min_value"] = 0
        if lt_match:
            kwargs["max_value"] = float(lt_match.group(1))
        return AIGeneratedRule(
            column_name=column,
            rule_type="range",
            expectation_type="expect_column_values_to_be_between",
            expectation_kwargs=kwargs,
            description=text.strip().capitalize(),
            reasoning="Numeric range from text",
            confidence_score=0.7,
        )

    raise ValueError(
        f"Could not parse rule locally: '{natural_language}'. "
        "Try a clearer phrase like 'email must be unique' or 'salary must be greater than 0'."
    )


def _generate_deterministic_rules(
    table_name: str,
    columns: list[dict[str, Any]],
    stats: dict[str, Any],
) -> list[AIGeneratedRule]:
    """Deterministic rules from schema and stats."""
    rules = []
    col_stats_map = {s["column_name"]: s for s in stats.get("column_stats", [])}

    rules.append(AIGeneratedRule(
        column_name=None,
        rule_type="row_count",
        expectation_type="expect_table_row_count_to_be_between",
        expectation_kwargs={"min_value": 1},
        description="Table must have at least 1 row",
        reasoning="Table should not be empty",
        confidence_score=0.9,
    ))

    for col in columns:
        name = col["name"]
        dtype = col.get("data_type", "").lower()
        col_stat = col_stats_map.get(name, {})
        null_pct = col_stat.get("null_percent", 100)

        if col.get("primary_key"):
            rules.append(AIGeneratedRule(
                column_name=name,
                rule_type="not_null",
                expectation_type="expect_column_values_to_not_be_null",
                expectation_kwargs={"column": name},
                description=f"{name} must not be null (primary key)",
                reasoning="Primary key column",
                confidence_score=0.99,
            ))
            rules.append(AIGeneratedRule(
                column_name=name,
                rule_type="unique",
                expectation_type="expect_column_values_to_be_unique",
                expectation_kwargs={"column": name},
                description=f"{name} must be unique (primary key)",
                reasoning="Primary key must be unique",
                confidence_score=0.99,
            ))
            continue

        if null_pct < 5:
            rules.append(AIGeneratedRule(
                column_name=name,
                rule_type="not_null",
                expectation_type="expect_column_values_to_not_be_null",
                expectation_kwargs={"column": name},
                description=f"{name} must not be null",
                reasoning=f"{null_pct:.1f}% nulls in current data",
                confidence_score=0.85,
            ))

        name_lower = name.lower()
        if "email" in name_lower:
            rules.append(AIGeneratedRule(
                column_name=name,
                rule_type="not_null",
                expectation_type="expect_column_values_to_not_be_null",
                expectation_kwargs={"column": name},
                description=f"{name} must not be null",
                reasoning="Column name suggests email",
                confidence_score=0.95,
            ))
            rules.append(AIGeneratedRule(
                column_name=name,
                rule_type="regex",
                expectation_type="expect_column_values_to_match_regex",
                expectation_kwargs={"column": name, "regex": EMAIL_REGEX},
                description=f"{name} must be a valid email address",
                reasoning="Column name suggests email",
                confidence_score=0.9,
            ))
            rules.append(AIGeneratedRule(
                column_name=name,
                rule_type="unique",
                expectation_type="expect_column_values_to_be_unique",
                expectation_kwargs={"column": name},
                description=f"{name} must be unique",
                reasoning="Email columns are often unique",
                confidence_score=0.85,
            ))
            continue

        if any(token in name_lower for token in ("phone", "url", "name", "title", "description")):
            pass
        elif ("currency" in name_lower or "amount" in name_lower or "salary" in name_lower
              or "value" in name_lower or "price" in name_lower):
            rules.append(AIGeneratedRule(
                column_name=name,
                rule_type="range",
                expectation_type="expect_column_values_to_be_between",
                expectation_kwargs={"column": name, "min_value": 0},
                description=f"{name} must be zero or positive",
                reasoning="Amount columns are usually >= 0",
                confidence_score=0.85,
            ))

        if "int" in dtype or "serial" in dtype:
            if "id" in name_lower:
                rules.append(AIGeneratedRule(
                    column_name=name,
                    rule_type="positive",
                    expectation_type="expect_column_values_to_be_between",
                    expectation_kwargs={"column": name, "min_value": 1},
                    description=f"{name} must be a positive integer",
                    reasoning="ID column",
                    confidence_score=0.85,
                ))

        distinct_count = col_stat.get("distinct_count", 0)
        row_count = stats.get("row_count", 0)
        is_text = "varchar" in dtype or "text" in dtype or "char" in dtype
        is_enum_like = any(token in name_lower for token in ("status", "type", "category", "state", "level", "department"))
        if (
            is_text
            and is_enum_like
            and row_count > 0
            and 0 < distinct_count <= 10
        ):
            sample_values = col_stat.get("sample_values", [])
            if sample_values and len(sample_values) <= 10:
                rules.append(AIGeneratedRule(
                    column_name=name,
                    rule_type="categorical",
                    expectation_type="expect_column_values_to_be_in_set",
                    expectation_kwargs={"column": name, "value_set": [str(v) for v in sample_values if v is not None]},
                    description=f"{name} must be one of the known values",
                    reasoning=f"{distinct_count} distinct values",
                    confidence_score=0.75,
                ))

    return rules
