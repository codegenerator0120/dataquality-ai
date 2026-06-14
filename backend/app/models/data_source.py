import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, func, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    connection_string: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    table_metadata: Mapped[list["TableMetadata"]] = relationship(back_populates="data_source", cascade="all, delete-orphan")
    quality_rules: Mapped[list["QualityRule"]] = relationship(back_populates="data_source", cascade="all, delete-orphan")
    validation_runs: Mapped[list["ValidationRun"]] = relationship(back_populates="data_source", cascade="all, delete-orphan")
