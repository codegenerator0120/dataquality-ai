from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from app.models.validation_run import RunStatus


class ValidationRunRequest(BaseModel):
    data_source_id: str
    table_name: str
    rule_ids: Optional[list[str]] = None  # None = run all active rules


class ValidationResultRead(BaseModel):
    id: str
    run_id: str
    quality_rule_id: str
    table_name: str
    column_name: Optional[str]
    expectation_type: str
    success: bool
    observed_value: Optional[Any]
    unexpected_count: Optional[int]
    unexpected_percent: Optional[float]
    unexpected_values: Optional[list[Any]]
    error_message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class ValidationSummary(BaseModel):
    total_rules: int
    passed_rules: int
    failed_rules: int
    success_rate: float
    failed_columns: list[str]
    critical_failures: list[dict[str, Any]]


class ValidationRunRead(BaseModel):
    id: str
    data_source_id: str
    table_name: str
    status: RunStatus
    total_rules: int
    passed_rules: int
    failed_rules: int
    success_rate: Optional[float]
    error_message: Optional[str]
    summary: Optional[dict[str, Any]]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    results: list[ValidationResultRead] = []

    model_config = {"from_attributes": True}
