from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.data_source_repo import DataSourceRepository
from app.repositories.table_metadata_repo import TableMetadataRepository
from app.services import table_service
from app.schemas.table import TableListResponse, TableDetailResponse
from app.utils.json_utils import json_safe

router = APIRouter(prefix="/tables", tags=["tables"])


@router.get("/{source_id}", response_model=TableListResponse)
async def list_tables(source_id: str, db: AsyncSession = Depends(get_db)):
    source = await DataSourceRepository(db).get_by_id(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")
    try:
        return await table_service.list_tables(source.connection_string, source_id)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database connection failed: {str(e)[:200]}")


@router.get("/{source_id}/{table_name}", response_model=TableDetailResponse)
async def get_table_detail(
    source_id: str,
    table_name: str,
    schema_name: str = "public",
    db: AsyncSession = Depends(get_db),
):
    source = await DataSourceRepository(db).get_by_id(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")

    try:
        detail = await table_service.get_table_detail(
            source.connection_string, source_id, table_name, schema_name
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Failed to inspect table: {str(e)[:200]}")

    meta_repo = TableMetadataRepository(db)
    await meta_repo.upsert(
        data_source_id=source_id,
        table_name=table_name,
        schema_name=schema_name,
        row_count=detail.stats.row_count,
        column_count=detail.stats.column_count,
        columns_info=json_safe([c.model_dump() for c in detail.columns]),
        sample_data=json_safe(detail.sample_rows),
        stats=json_safe(detail.stats.model_dump()),
    )

    return detail
