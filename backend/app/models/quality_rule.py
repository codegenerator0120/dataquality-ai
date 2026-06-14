import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, func, Text, JSON, Float, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models._enum import pg_enum
import enum


class RuleStatus(str, enum.Enum):
    SUGGESTED = "suggested"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EDITED = "edited"


class RuleSource(str, enum.Enum):
    AI_GENERATED = "ai_generated"
    NATURAL_LANGUAGE = "natural_language"
    MANUAL = "manual"


class QualityRule(Base):
    __tablename__ = "quality_rules"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    data_source_id: Mapped[str] = mapped_column(String, ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False, index=True)
    table_metadata_id: Mapped[str] = mapped_column(String, ForeignKey("table_metadata.id", ondelete="CASCADE"), nullable=False, index=True)
    table_name: Mapped[str] = mapped_column(String(255), nullable=False)
    column_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    rule_type: Mapped[str] = mapped_column(String(100), nullable=False)
    expectation_type: Mapped[str] = mapped_column(String(200), nullable=False)
    expectation_kwargs: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[RuleStatus] = mapped_column(
        pg_enum(RuleStatus, "rulestatus"), default=RuleStatus.SUGGESTED, nullable=False
    )
    source: Mapped[RuleSource] = mapped_column(
        pg_enum(RuleSource, "rulesource"), default=RuleSource.AI_GENERATED, nullable=False
    )
    natural_language_input: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    data_source: Mapped["DataSource"] = relationship(back_populates="quality_rules")
    table_metadata: Mapped["TableMetadata"] = relationship(back_populates="quality_rules")
    validation_results: Mapped[list["ValidationResult"]] = relationship(back_populates="quality_rule", cascade="all, delete-orphan")
