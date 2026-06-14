// Data Sources
export interface DataSource {
  id: string;
  name: string;
  description?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DataSourceCreate {
  name: string;
  connection_string: string;
  description?: string;
}

export interface ConnectionTestResponse {
  success: boolean;
  message: string;
  tables_count?: number;
}

// Tables
export interface ColumnInfo {
  name: string;
  data_type: string;
  nullable: boolean;
  primary_key: boolean;
  foreign_key?: string;
  default?: string;
  semantic_type?: string;
}

export interface ColumnStats {
  column_name: string;
  null_count: number;
  null_percent: number;
  distinct_count: number;
  distinct_percent: number;
  min_value?: number | string;
  max_value?: number | string;
  mean_value?: number;
  sample_values: (string | number | null)[];
}

export interface TableStats {
  row_count: number;
  column_count: number;
  column_stats: ColumnStats[];
}

export interface TableListItem {
  table_name: string;
  schema_name: string;
  row_count?: number;
  column_count?: number;
  has_rules: boolean;
  last_validated_at?: string;
}

export interface TableListResponse {
  data_source_id: string;
  tables: TableListItem[];
  total: number;
}

export interface TableDetailResponse {
  data_source_id: string;
  table_name: string;
  schema_name: string;
  columns: ColumnInfo[];
  stats: TableStats;
  sample_rows: Record<string, unknown>[];
  last_profiled_at?: string;
}

// Rules
export type RuleStatus = "suggested" | "accepted" | "rejected" | "edited";
export type RuleSource = "ai_generated" | "natural_language" | "manual";

export interface AIGeneratedRule {
  column_name?: string;
  rule_type: string;
  expectation_type: string;
  expectation_kwargs: Record<string, unknown>;
  description: string;
  reasoning: string;
  confidence_score: number;
}

export interface QualityRule {
  id: string;
  data_source_id: string;
  table_metadata_id: string;
  table_name: string;
  column_name?: string;
  rule_type: string;
  expectation_type: string;
  expectation_kwargs: Record<string, unknown>;
  description?: string;
  reasoning?: string;
  confidence_score?: number;
  status: RuleStatus;
  source: RuleSource;
  natural_language_input?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface RuleGenerateResponse {
  data_source_id: string;
  table_name: string;
  rules: AIGeneratedRule[];
  total_generated: number;
  total_created: number;
  total_skipped: number;
  model_used: string;
}

export interface NLRuleResponse {
  natural_language: string;
  parsed_rule: AIGeneratedRule;
  saved_rule_id?: string;
  confidence: "high" | "medium" | "low";
  already_exists?: boolean;
}

// Validations
export type RunStatus = "pending" | "running" | "completed" | "failed";

export interface ValidationResult {
  id: string;
  run_id: string;
  quality_rule_id: string;
  table_name: string;
  column_name?: string;
  expectation_type: string;
  success: boolean;
  observed_value?: unknown;
  unexpected_count?: number;
  unexpected_percent?: number;
  unexpected_values?: unknown[];
  error_message?: string;
  created_at: string;
}

export interface ValidationRun {
  id: string;
  data_source_id: string;
  table_name: string;
  status: RunStatus;
  total_rules: number;
  passed_rules: number;
  failed_rules: number;
  success_rate?: number;
  error_message?: string;
  summary?: Record<string, unknown>;
  started_at?: string;
  completed_at?: string;
  created_at: string;
  results: ValidationResult[];
}
