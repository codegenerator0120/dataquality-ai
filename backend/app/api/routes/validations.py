import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.data_source_repo import DataSourceRepository
from app.repositories.rule_repo import RuleRepository
from app.repositories.validation_repo import ValidationRepository
from app.services import validation_service, table_service
from app.schemas.validation import ValidationRunRequest, ValidationRunRead

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/validations", tags=["validations"])


@router.post("/run", response_model=ValidationRunRead, status_code=200)
async def run_validation(
    payload: ValidationRunRequest,
    db: AsyncSession = Depends(get_db),
):
    source = await DataSourceRepository(db).get_by_id(payload.data_source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")

    rule_repo = RuleRepository(db)
    if payload.rule_ids:
        rules = [await rule_repo.get_by_id(rid) for rid in payload.rule_ids]
        rules = [r for r in rules if r is not None]
    else:
        rules = await rule_repo.list_active_accepted(payload.data_source_id, payload.table_name)

    if not rules:
        raise HTTPException(
            status_code=422,
            detail="No accepted rules found for this table. Please generate and accept rules first.",
        )

    val_repo = ValidationRepository(db)
    run = await val_repo.create_run(
        payload.data_source_id,
        payload.table_name,
        total_rules=len(rules),
    )

    try:
        await val_repo.mark_running(run.id)

        connection_string = table_service.normalize_connection_string(source.connection_string)
        rule_map = {r.id: r for r in rules}
        results, summary = await validation_service.run_validation(
            connection_string=connection_string,
            table_name=payload.table_name,
            rules=rules,
        )

        for result in results:
            rid = result.get("quality_rule_id")
            if rid and rid in rule_map:
                rule = rule_map[rid]
                result["column_name"] = rule.column_name
                result["expectation_type"] = rule.expectation_type

        await val_repo.complete_run(run.id, results, summary)
    except Exception as exc:
        logger.exception("Validation run %s failed", run.id)
        await val_repo.fail_run(run.id, str(exc))

    completed = await val_repo.get_run_with_results(run.id)
    if not completed:
        raise HTTPException(status_code=500, detail="Validation run could not be loaded after execution")
    return completed


@router.get("/runs/{source_id}", response_model=list[ValidationRunRead])
async def list_runs(
    source_id: str,
    table_name: str | None = None,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    return await ValidationRepository(db).list_runs(source_id, table_name, limit)


@router.get("/run/{run_id}", response_model=ValidationRunRead)
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)):
    run = await ValidationRepository(db).get_run_with_results(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Validation run not found")
    return run
