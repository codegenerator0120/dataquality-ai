import axios from "axios";
import type {
  DataSource,
  DataSourceCreate,
  ConnectionTestResponse,
  TableListResponse,
  TableDetailResponse,
  QualityRule,
  RuleStatus,
  RuleGenerateResponse,
  NLRuleResponse,
  ValidationRun,
} from "@/types";

const api = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
  timeout: 60000,
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail ?? error.message ?? "Unknown error";
    return Promise.reject(new Error(Array.isArray(message) ? message[0]?.msg ?? "Validation error" : message));
  }
);

// Data sources

export const dataSources = {
  list: () => api.get<DataSource[]>("/data-sources").then((r) => r.data),
  get: (id: string) => api.get<DataSource>(`/data-sources/${id}`).then((r) => r.data),
  create: (data: DataSourceCreate) => api.post<DataSource>("/data-sources", data).then((r) => r.data),
  update: (id: string, data: Partial<DataSourceCreate>) => api.patch<DataSource>(`/data-sources/${id}`, data).then((r) => r.data),
  delete: (id: string) => api.delete(`/data-sources/${id}`),
  test: (id: string) => api.post<ConnectionTestResponse>(`/data-sources/${id}/test`).then((r) => r.data),
};

// Tables

export const tables = {
  list: (sourceId: string) => api.get<TableListResponse>(`/tables/${sourceId}`).then((r) => r.data),
  detail: (sourceId: string, tableName: string) =>
    api.get<TableDetailResponse>(`/tables/${sourceId}/${tableName}`).then((r) => r.data),
};

// Rules

export const rules = {
  list: (sourceId: string, tableName: string, status?: RuleStatus) =>
    api.get<QualityRule[]>(`/rules/${sourceId}/${tableName}`, { params: { status } }).then((r) => r.data),
  generate: (sourceId: string, tableName: string, maxRules = 20) =>
    api.post<RuleGenerateResponse>("/rules/generate", {
      data_source_id: sourceId,
      table_name: tableName,
      max_rules: maxRules,
    }).then((r) => r.data),
  fromNL: (sourceId: string, tableName: string, naturalLanguage: string) =>
    api.post<NLRuleResponse>("/rules/from-natural-language", {
      data_source_id: sourceId,
      table_name: tableName,
      natural_language: naturalLanguage,
    }).then((r) => r.data),
  accept: (ruleId: string) => api.patch<QualityRule>(`/rules/${ruleId}/accept`).then((r) => r.data),
  reject: (ruleId: string) => api.patch<QualityRule>(`/rules/${ruleId}/reject`).then((r) => r.data),
  update: (ruleId: string, data: Partial<QualityRule>) =>
    api.patch<QualityRule>(`/rules/${ruleId}`, data).then((r) => r.data),
  delete: (ruleId: string) => api.delete(`/rules/${ruleId}`),
};

// Validations

export const validations = {
  run: (sourceId: string, tableName: string, ruleIds?: string[]) =>
    api.post<ValidationRun>("/validations/run", {
      data_source_id: sourceId,
      table_name: tableName,
      rule_ids: ruleIds,
    }).then((r) => r.data),
  getRun: (runId: string) => api.get<ValidationRun>(`/validations/run/${runId}`).then((r) => r.data),
  listRuns: (sourceId: string, tableName?: string, limit = 20) =>
    api.get<ValidationRun[]>(`/validations/runs/${sourceId}`, {
      params: { table_name: tableName, limit },
    }).then((r) => r.data),
};
