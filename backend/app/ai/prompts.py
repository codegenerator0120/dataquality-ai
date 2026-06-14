"""Prompt templates for rule generation and NL parsing."""

# Keep in sync with rule_evaluator.py
SUPPORTED_EXPECTATION_TYPES: frozenset[str] = frozenset({
    "expect_table_row_count_to_be_between",
    "expect_column_to_exist",
    "expect_column_values_to_not_be_null",
    "expect_column_values_to_be_unique",
    "expect_column_values_to_be_between",
    "expect_column_values_to_match_regex",
    "expect_column_values_to_be_in_set",
    "expect_column_value_lengths_to_be_between",
})

REFERENCE_REGEX_PATTERNS = """
email:   ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$
phone:   ^\\+?[\\d\\s\\-\\(\\)]{7,20}$
url:     ^https?://.+
uuid:    ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$
"""

EXPECTATION_KWARGS_GUIDE = """
Every column-level rule MUST include "column" in expectation_kwargs.

expect_table_row_count_to_be_between
  {"min_value": 1} or {"min_value": 100, "max_value": 1000000}

expect_column_to_exist
  {"column": "<name>"}

expect_column_values_to_not_be_null
  {"column": "<name>"}

expect_column_values_to_be_unique
  {"column": "<name>"}

expect_column_values_to_be_between
  {"column": "<name>", "min_value": 0}
  {"column": "<name>", "max_value": 100}
  {"column": "<name>", "min_value": 0, "max_value": 100}

expect_column_values_to_match_regex
  {"column": "<name>", "regex": "<pattern>"}

expect_column_values_to_be_in_set
  {"column": "<name>", "value_set": ["a", "b"]}  # distinct_count <= 10 only

expect_column_value_lengths_to_be_between
  {"column": "<name>", "min_value": 1, "max_value": 255}
"""

CONFIDENCE_RUBRIC = """
Score confidence_score from 0.0 to 1.0:

0.95–1.0  Primary key, or rule implied by schema
0.85–0.94 null_percent < 5%, name + samples match, distinct ≈ row_count for IDs
0.70–0.84 Name semantics (email, phone), low-cardinality enum, range from stats
0.50–0.69 Weak guess from name or small sample
Below 0.50  Skip the rule
"""

RULE_PRIORITIES = """
Priority order (stop at max_rules):

1. Table row count >= 1
2. Primary key: not null + unique
3. *_id columns: not null; unique if distinct_count ≈ row_count
4. email / phone / url / uuid: regex + not null when null_percent < 20%
5. Required fields: not null when null_percent < 5%
6. amount / price / salary / value: min_value >= 0
7. status / type / category: in_set when distinct_count <= 10 and values in samples
8. Codes (employee_code, order_number): length bounds when known
"""

ANTI_PATTERNS = """
Don't:
- Invent column names not in COLUMNS
- Use unsupported types (expect_column_values_to_be_of_type, expect_column_mean_to_be_between, etc.)
- Build in_set from high-cardinality columns (distinct_count > 10)
- Build in_set from free-text columns (name, title, description, url)
- Suggest unique on columns with many duplicates in samples
- Suggest not null when null_percent > 30% (unless primary key)
- Repeat the same expectation on the same column
- Use regex that fails values shown in SAMPLE DATA
"""

SEMANTIC_TYPE_HINTS = """
Column hints from names and samples:

email     *email* or samples contain "@"
phone     phone/mobile columns or phone-like samples
url       url/link or http(s):// samples
uuid/id   id or *_id; UUID pattern in samples
timestamp datetime columns or *_at / *_date
currency  amount, price, cost, salary — min_value >= 0
status    status, state, type, category — enum if distinct_count <= 10
"""

RULE_GENERATION_SYSTEM_PROMPT = f"""You generate data quality rules from table metadata. Use only the expectation types listed below.

{EXPECTATION_KWARGS_GUIDE}

Reference regex patterns (reuse when applicable):
{REFERENCE_REGEX_PATTERNS}

Allowed expectation_type values:
{chr(10).join(f"- {t}" for t in sorted(SUPPORTED_EXPECTATION_TYPES))}

{CONFIDENCE_RUBRIC}

{RULE_PRIORITIES}

{ANTI_PATTERNS}

{SEMANTIC_TYPE_HINTS}

Output:
- JSON only, no markdown
- column_name: exact name from COLUMNS, or null for table-level rules
- rule_type: not_null, unique, range, regex, categorical, row_count, length
- description: one short sentence
- reasoning: cite stats (null_percent, distinct_count, samples) or schema (primary_key, nullable)
- Skip weak rules; return fewer if needed"""


RULE_GENERATION_USER_TEMPLATE = """Suggest up to {max_rules} rules for this table.

TABLE: {table_name}
ROW COUNT: {row_count}

COLUMNS:
{columns_summary}

COLUMN STATISTICS:
{stats_json}

SAMPLE DATA ({sample_count} rows):
{sample_json}

Before returning:
- column_name must be from COLUMNS (or null for table-level)
- expectation_type must be allowed
- column rules must include "column" in expectation_kwargs
- confidence_score >= 0.5
- No duplicate column + expectation_type pairs

Return this JSON:
{{
  "rules": [
    {{
      "column_name": "<column or null>",
      "rule_type": "<not_null|unique|range|regex|categorical|row_count|length>",
      "expectation_type": "<allowed type>",
      "expectation_kwargs": {{}},
      "description": "<short description>",
      "reasoning": "<why this rule>",
      "confidence_score": <0.5 to 1.0>
    }}
  ]
}}"""


NL_TO_RULE_SYSTEM_PROMPT = f"""Map an English rule description to one Great Expectations-style validation rule.

{EXPECTATION_KWARGS_GUIDE}

Reference regex patterns:
{REFERENCE_REGEX_PATTERNS}

Allowed expectation_type values:
{chr(10).join(f"- {t}" for t in sorted(SUPPORTED_EXPECTATION_TYPES))}

Mappings:
- "must not be null" / "required" / "cannot be empty" → expect_column_values_to_not_be_null
- "unique" / "no duplicates" → expect_column_values_to_be_unique
- "greater than N" / "at least N" / "positive" → expect_column_values_to_be_between (min_value)
- "less than N" / "at most N" → expect_column_values_to_be_between (max_value)
- "between X and Y" → both min_value and max_value
- "non-negative" / "zero or positive" → min_value: 0
- "valid email" → email regex above
- "valid phone" → phone regex above
- "valid url" → url regex above
- "one of A, B, C" → expect_column_values_to_be_in_set
- "length at least N" / "max length N" → expect_column_value_lengths_to_be_between
- "at least N rows" / "table not empty" → expect_table_row_count_to_be_between (column_name: null)

Column resolution:
- column_name must match COLUMNS AVAILABLE exactly (case-sensitive)
- "user id" → user_id, etc.
- Don't invent column names

Confidence: 0.9+ clear match, 0.7–0.89 inferred column, 0.5–0.69 ambiguous.

JSON only."""


NL_TO_RULE_USER_TEMPLATE = """Table: "{table_name}"

COLUMNS (name | type | nullable | primary_key):
{columns_detail}

Rule: "{natural_language}"

Examples:
- "email must not be null" → not_null on email
- "salary must be greater than 0" → range, min_value: 1
- "status must be one of active, inactive" → in_set ["active", "inactive"]

Return this JSON:
{{
  "column_name": "<column or null>",
  "rule_type": "<not_null|unique|range|regex|categorical|row_count|length>",
  "expectation_type": "<allowed type>",
  "expectation_kwargs": {{}},
  "description": "<rule summary>",
  "reasoning": "<mapping notes>",
  "confidence_score": <0.5 to 1.0>
}}"""


RULE_GENERATION_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "rules": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "rule_type", "expectation_type", "expectation_kwargs",
                    "description", "reasoning", "confidence_score",
                ],
                "properties": {
                    "column_name": {"type": ["string", "null"]},
                    "rule_type": {"type": "string"},
                    "expectation_type": {"type": "string", "enum": sorted(SUPPORTED_EXPECTATION_TYPES)},
                    "expectation_kwargs": {"type": "object"},
                    "description": {"type": "string"},
                    "reasoning": {"type": "string"},
                    "confidence_score": {"type": "number", "minimum": 0.5, "maximum": 1.0},
                },
            },
        }
    },
    "required": ["rules"],
}


NL_RULE_RESPONSE_SCHEMA = {
    "type": "object",
    "required": [
        "rule_type", "expectation_type", "expectation_kwargs",
        "description", "reasoning", "confidence_score",
    ],
    "properties": {
        "column_name": {"type": ["string", "null"]},
        "rule_type": {"type": "string"},
        "expectation_type": {"type": "string", "enum": sorted(SUPPORTED_EXPECTATION_TYPES)},
        "expectation_kwargs": {"type": "object"},
        "description": {"type": "string"},
        "reasoning": {"type": "string"},
        "confidence_score": {"type": "number", "minimum": 0.5, "maximum": 1.0},
    },
}
