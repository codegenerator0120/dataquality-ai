from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.validation_run import ValidationRun, RunStatus
from app.models.validation_result import ValidationResult
from app.schemas.validation import ValidationSummary
import uuid


class ValidationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_run(
        self,
        data_source_id: str,
        table_name: str,
        total_rules: int = 0,
    ) -> ValidationRun:
        run = ValidationRun(
            id=str(uuid.uuid4()),
            data_source_id=data_source_id,
            table_name=table_name,
            status=RunStatus.PENDING,
            total_rules=total_rules,
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)
        return run

    async def mark_running(self, run_id: str) -> ValidationRun | None:
        run = await self.get_run(run_id)
        if not run:
            return None
        run.status = RunStatus.RUNNING
        run.started_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(run)
        return run

    async def complete_run(
        self,
        run_id: str,
        results: list[dict],
        summary: ValidationSummary,
    ) -> ValidationRun | None:
        run = await self.get_run(run_id)
        if not run:
            return None

        run.status = RunStatus.COMPLETED
        run.completed_at = datetime.now(timezone.utc)
        run.total_rules = summary.total_rules
        run.passed_rules = summary.passed_rules
        run.failed_rules = summary.failed_rules
        run.success_rate = summary.success_rate
        run.summary = summary.model_dump()

        for result_data in results:
            result = ValidationResult(
                id=str(uuid.uuid4()),
                run_id=run_id,
                quality_rule_id=result_data["quality_rule_id"],
                table_name=run.table_name,
                column_name=result_data.get("column_name"),
                expectation_type=result_data.get("expectation_type", ""),
                success=result_data["success"],
                observed_value=result_data.get("observed_value"),
                unexpected_count=result_data.get("unexpected_count"),
                unexpected_percent=result_data.get("unexpected_percent"),
                unexpected_values=result_data.get("unexpected_values"),
                error_message=result_data.get("error_message"),
                result_detail=result_data.get("result_detail"),
            )
            self.db.add(result)

        await self.db.commit()
        return await self.get_run_with_results(run_id)

    async def fail_run(self, run_id: str, error_message: str) -> None:
        run = await self.get_run(run_id)
        if run:
            run.status = RunStatus.FAILED
            run.error_message = error_message[:500]
            run.completed_at = datetime.now(timezone.utc)
            await self.db.commit()

    async def get_run(self, run_id: str) -> ValidationRun | None:
        result = await self.db.execute(select(ValidationRun).where(ValidationRun.id == run_id))
        return result.scalar_one_or_none()

    async def get_run_with_results(self, run_id: str) -> ValidationRun | None:
        result = await self.db.execute(
            select(ValidationRun)
            .options(selectinload(ValidationRun.results))
            .where(ValidationRun.id == run_id)
        )
        return result.scalar_one_or_none()

    async def list_runs(
        self,
        data_source_id: str,
        table_name: str | None = None,
        limit: int = 20,
        include_results: bool = True,
    ) -> list[ValidationRun]:
        query = select(ValidationRun).where(ValidationRun.data_source_id == data_source_id)
        if table_name:
            query = query.where(ValidationRun.table_name == table_name)
        if include_results:
            query = query.options(selectinload(ValidationRun.results))
        query = query.order_by(ValidationRun.created_at.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())
