from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.data_source import DataSource
from app.schemas.data_source import DataSourceCreate, DataSourceUpdate
import uuid


class DataSourceRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: DataSourceCreate) -> DataSource:
        source = DataSource(
            id=str(uuid.uuid4()),
            name=data.name,
            connection_string=data.connection_string,
            description=data.description,
        )
        self.db.add(source)
        await self.db.commit()
        await self.db.refresh(source)
        return source

    async def get_by_id(self, source_id: str) -> DataSource | None:
        result = await self.db.execute(select(DataSource).where(DataSource.id == source_id))
        return result.scalar_one_or_none()

    async def list_all(self) -> list[DataSource]:
        result = await self.db.execute(select(DataSource).where(DataSource.is_active == True).order_by(DataSource.created_at.desc()))
        return list(result.scalars().all())

    async def update(self, source_id: str, data: DataSourceUpdate) -> DataSource | None:
        source = await self.get_by_id(source_id)
        if not source:
            return None
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(source, field, value)
        await self.db.commit()
        await self.db.refresh(source)
        return source

    async def delete(self, source_id: str) -> bool:
        source = await self.get_by_id(source_id)
        if not source:
            return False
        await self.db.delete(source)
        await self.db.commit()
        return True
