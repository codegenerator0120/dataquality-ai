from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.data_source_repo import DataSourceRepository
from app.repositories.rule_repo import RuleRepository
from app.repositories.table_metadata_repo import TableMetadataRepository
from app.schemas.rule import (
    QualityRuleRead,
    QualityRuleUpdate,
    RuleGenerateRequest,
    RuleGenerateResponse,
    NLRuleRequest,
    NLRuleResponse,
)
from app.models.quality_rule import RuleStatus, RuleSource
from app.ai import rule_generator
from app.core.config import settings

router = APIRouter(prefix="/rules", tags=["rules"])


@router.post("/generate", response_model=RuleGenerateResponse)
async def generate_rules(payload: RuleGenerateRequest, db: AsyncSession = Depends(get_db)):
    """Generate rules from table metadata."""
    source = await DataSourceRepository(db).get_by_id(payload.data_source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")

    meta = await TableMetadataRepository(db).get_by_table(payload.data_source_id, payload.table_name)
    if not meta:
        raise HTTPException(
            status_code=404,
            detail=f"Table '{payload.table_name}' is not profiled yet. Open the table overview first.",
        )

    columns = meta.columns_info or []
    stats = meta.stats or {}
    sample = meta.sample_data or []

    generated = await rule_generator.generate_rules_from_metadata(
        table_name=payload.table_name,
        columns=columns,
        stats=stats,
        sample_rows=sample,
        max_rules=payload.max_rules,
    )

    rule_repo = RuleRepository(db)
    created = await rule_repo.bulk_create_from_ai(
        data_source_id=payload.data_source_id,
        table_metadata_id=meta.id,
        table_name=payload.table_name,
        rules=generated,
        source=RuleSource.AI_GENERATED,
    )

    return RuleGenerateResponse(
        data_source_id=payload.data_source_id,
        table_name=payload.table_name,
        rules=generated,
        total_generated=len(generated),
        total_created=len(created),
        total_skipped=len(generated) - len(created),
        model_used=settings.OPENAI_MODEL,
    )


@router.post("/from-natural-language", response_model=NLRuleResponse)
async def create_rule_from_nl(payload: NLRuleRequest, db: AsyncSession = Depends(get_db)):
    """Parse a natural-language rule."""
    source = await DataSourceRepository(db).get_by_id(payload.data_source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")

    meta = await TableMetadataRepository(db).get_by_table(payload.data_source_id, payload.table_name)
    if not meta:
        raise HTTPException(
            status_code=404,
            detail=f"Table '{payload.table_name}' must be profiled before adding rules.",
        )

    columns = meta.columns_info or []

    try:
        parsed = await rule_generator.parse_natural_language_rule(
            natural_language=payload.natural_language,
            table_name=payload.table_name,
            columns=columns,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not parse rule: {str(exc)[:200]}")

    rule_repo = RuleRepository(db)
    existing = await rule_repo.find_equivalent_rule(
        payload.data_source_id,
        payload.table_name,
        parsed,
    )
    if existing:
        confidence_label = (
            "high" if parsed.confidence_score >= 0.8
            else "medium" if parsed.confidence_score >= 0.5
            else "low"
        )
        return NLRuleResponse(
            natural_language=payload.natural_language,
            parsed_rule=parsed,
            saved_rule_id=existing.id,
            confidence=confidence_label,
            already_exists=True,
        )

    saved = await rule_repo.bulk_create_from_ai(
        data_source_id=payload.data_source_id,
        table_metadata_id=meta.id,
        table_name=payload.table_name,
        rules=[parsed],
        source=RuleSource.NATURAL_LANGUAGE,
        natural_language_input=payload.natural_language,
    )

    confidence_label = "high" if parsed.confidence_score >= 0.8 else "medium" if parsed.confidence_score >= 0.5 else "low"

    return NLRuleResponse(
        natural_language=payload.natural_language,
        parsed_rule=parsed,
        saved_rule_id=saved[0].id if saved else None,
        confidence=confidence_label,
        already_exists=False,
    )


@router.get("/{source_id}/{table_name}", response_model=list[QualityRuleRead])
async def list_rules(
    source_id: str,
    table_name: str,
    status: RuleStatus | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await RuleRepository(db).list_by_table(source_id, table_name, status=status)


@router.patch("/{rule_id}", response_model=QualityRuleRead)
async def update_rule(rule_id: str, payload: QualityRuleUpdate, db: AsyncSession = Depends(get_db)):
    rule = await RuleRepository(db).update(rule_id, payload)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.patch("/{rule_id}/accept", response_model=QualityRuleRead)
async def accept_rule(rule_id: str, db: AsyncSession = Depends(get_db)):
    rule = await RuleRepository(db).update_status(rule_id, RuleStatus.ACCEPTED)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.patch("/{rule_id}/reject", response_model=QualityRuleRead)
async def reject_rule(rule_id: str, db: AsyncSession = Depends(get_db)):
    rule = await RuleRepository(db).update_status(rule_id, RuleStatus.REJECTED)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(rule_id: str, db: AsyncSession = Depends(get_db)):
    deleted = await RuleRepository(db).delete(rule_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Rule not found")
