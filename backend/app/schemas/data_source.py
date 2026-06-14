from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional


class DataSourceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    connection_string: str = Field(..., min_length=10)
    description: Optional[str] = None

    @field_validator("connection_string")
    @classmethod
    def validate_connection_string(cls, v: str) -> str:
        if not (v.startswith("postgresql://") or v.startswith("postgres://")):
            raise ValueError("Only PostgreSQL connection strings are supported")
        return v


class DataSourceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class DataSourceRead(BaseModel):
    id: str
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConnectionTestResponse(BaseModel):
    success: bool
    message: str
    tables_count: Optional[int] = None
