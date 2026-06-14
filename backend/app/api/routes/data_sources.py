from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.data_source_repo import DataSourceRepository
from app.schemas.data_source import DataSourceCreate, DataSourceUpdate, DataSourceRead, ConnectionTestResponse
from app.services import table_service

router = APIRouter(prefix="/data-sources", tags=["data-sources"])


@router.post("", response_model=DataSourceRead, status_code=status.HTTP_201_CREATED)
async def create_data_source(payload: DataSourceCreate, db: AsyncSession = Depends(get_db)):
    repo = DataSourceRepository(db)
    payload.connection_string = table_service.normalize_connection_string(payload.connection_string)
    return await repo.create(payload)


@router.get("", response_model=list[DataSourceRead])
async def list_data_sources(db: AsyncSession = Depends(get_db)):
    repo = DataSourceRepository(db)
    return await repo.list_all()


@router.get("/{source_id}", response_model=DataSourceRead)
async def get_data_source(source_id: str, db: AsyncSession = Depends(get_db)):
    repo = DataSourceRepository(db)
    source = await repo.get_by_id(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")
    return source


@router.patch("/{source_id}", response_model=DataSourceRead)
async def update_data_source(source_id: str, payload: DataSourceUpdate, db: AsyncSession = Depends(get_db)):
    repo = DataSourceRepository(db)
    source = await repo.update(source_id, payload)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")
    return source


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_data_source(source_id: str, db: AsyncSession = Depends(get_db)):
    repo = DataSourceRepository(db)
    deleted = await repo.delete(source_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Data source not found")


@router.post("/{source_id}/test", response_model=ConnectionTestResponse)
async def test_connection(source_id: str, db: AsyncSession = Depends(get_db)):
    repo = DataSourceRepository(db)
    source = await repo.get_by_id(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")
    success, message, count = await table_service.test_connection(source.connection_string)
    return ConnectionTestResponse(success=success, message=message, tables_count=count)
