from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.table_metadata import TableMetadata
import uuid


class TableMetadataRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def upsert(
        self,
        data_source_id: str,
        table_name: str,
        schema_name: str,
        row_count: int,
        column_count: int,
        columns_info: list,
        sample_data: list,
        stats: dict,
    ) -> TableMetadata:
        existing = await self.get_by_table(data_source_id, table_name)
        if existing:
            existing.row_count = row_count
            existing.column_count = column_count
            existing.columns_info = columns_info
            existing.sample_data = sample_data
            existing.stats = stats
            existing.last_profiled_at = datetime.now(timezone.utc)
            await self.db.commit()
            await self.db.refresh(existing)
            return existing

        metadata = TableMetadata(
            id=str(uuid.uuid4()),
            data_source_id=data_source_id,
            table_name=table_name,
            schema_name=schema_name,
            row_count=row_count,
            column_count=column_count,
            columns_info=columns_info,
            sample_data=sample_data,
            stats=stats,
            last_profiled_at=datetime.now(timezone.utc),
        )
        self.db.add(metadata)
        await self.db.commit()
        await self.db.refresh(metadata)
        return metadata

    async def get_by_table(self, data_source_id: str, table_name: str) -> TableMetadata | None:
        result = await self.db.execute(
            select(TableMetadata).where(
                TableMetadata.data_source_id == data_source_id,
                TableMetadata.table_name == table_name,
            )
        )
        return result.scalar_one_or_none()

    async def list_by_source(self, data_source_id: str) -> list[TableMetadata]:
        result = await self.db.execute(
            select(TableMetadata).where(TableMetadata.data_source_id == data_source_id)
        )
        return list(result.scalars().all())
