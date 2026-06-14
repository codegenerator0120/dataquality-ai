from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class ColumnInfo(BaseModel):
    name: str
    data_type: str
    nullable: bool
    primary_key: bool = False
    foreign_key: Optional[str] = None
    default: Optional[str] = None
    semantic_type: Optional[str] = None


class ColumnStats(BaseModel):
    column_name: str
    null_count: int
    null_percent: float
    distinct_count: int
    distinct_percent: float
    min_value: Optional[Any] = None
    max_value: Optional[Any] = None
    mean_value: Optional[float] = None
    sample_values: list[Any] = []


class TableStats(BaseModel):
    row_count: int
    column_count: int
    column_stats: list[ColumnStats] = []


class TableListItem(BaseModel):
    table_name: str
    schema_name: str
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    has_rules: bool = False
    last_validated_at: Optional[datetime] = None


class TableListResponse(BaseModel):
    data_source_id: str
    tables: list[TableListItem]
    total: int


class TableDetailResponse(BaseModel):
    data_source_id: str
    table_name: str
    schema_name: str
    columns: list[ColumnInfo]
    stats: TableStats
    sample_rows: list[dict[str, Any]]
    last_profiled_at: Optional[datetime] = None
