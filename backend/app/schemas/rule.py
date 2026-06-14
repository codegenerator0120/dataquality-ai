from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Any
from datetime import datetime
from app.models.quality_rule import RuleStatus, RuleSource


class ExpectationConfig(BaseModel):
    expectation_type: str
    kwargs: dict[str, Any]


class QualityRuleCreate(BaseModel):
    data_source_id: str
    table_metadata_id: str
    table_name: str
    column_name: Optional[str] = None
    rule_type: str
    expectation_type: str
    expectation_kwargs: dict[str, Any] = {}
    description: Optional[str] = None
    reasoning: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    source: RuleSource = RuleSource.MANUAL
    natural_language_input: Optional[str] = None


class QualityRuleUpdate(BaseModel):
    rule_type: Optional[str] = None
    expectation_type: Optional[str] = None
    expectation_kwargs: Optional[dict[str, Any]] = None
    description: Optional[str] = None
    status: Optional[RuleStatus] = None
    is_active: Optional[bool] = None


class QualityRuleRead(BaseModel):
    id: str
    data_source_id: str
    table_metadata_id: str
    table_name: str
    column_name: Optional[str]
    rule_type: str
    expectation_type: str
    expectation_kwargs: dict[str, Any]
    description: Optional[str]
    reasoning: Optional[str]
    confidence_score: Optional[float]
    status: RuleStatus
    source: RuleSource
    natural_language_input: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RuleGenerateRequest(BaseModel):
    data_source_id: str
    table_name: str
    max_rules: int = Field(default=20, ge=1, le=50)


class AIGeneratedRule(BaseModel):
    column_name: Optional[str]
    rule_type: str
    expectation_type: str
    expectation_kwargs: dict[str, Any]
    description: str
    reasoning: str
    confidence_score: float = Field(ge=0.0, le=1.0)


class RuleGenerateResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    data_source_id: str
    table_name: str
    rules: list[AIGeneratedRule]
    total_generated: int
    total_created: int
    total_skipped: int
    model_used: str


class NLRuleRequest(BaseModel):
    data_source_id: str
    table_name: str
    natural_language: str = Field(..., min_length=3, max_length=500)


class NLRuleResponse(BaseModel):
    natural_language: str
    parsed_rule: AIGeneratedRule
    saved_rule_id: Optional[str] = None
    confidence: str
    already_exists: bool = False
