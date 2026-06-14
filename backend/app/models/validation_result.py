import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, func, JSON, Boolean, Integer, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class ValidationResult(Base):
    __tablename__ = "validation_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    run_id: Mapped[str] = mapped_column(String, ForeignKey("validation_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    quality_rule_id: Mapped[str] = mapped_column(String, ForeignKey("quality_rules.id", ondelete="CASCADE"), nullable=False, index=True)
    table_name: Mapped[str] = mapped_column(String(255), nullable=False)
    column_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    expectation_type: Mapped[str] = mapped_column(String(200), nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    observed_value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    unexpected_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unexpected_percent: Mapped[float | None] = mapped_column(JSON, nullable=True)
    unexpected_values: Mapped[list | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped["ValidationRun"] = relationship(back_populates="results")
    quality_rule: Mapped["QualityRule"] = relationship(back_populates="validation_results")
