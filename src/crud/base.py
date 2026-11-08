from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class CRUDBase[ModelType]:
    """Universal base CRUD class for performing common operations."""

    def __init__(
        self,
        model: type[ModelType],
    ) -> None:
        self.model = model

    async def get(
        self,
        obj_id: int | UUID,
        session: AsyncSession,
        is_active: bool | None = None,
    ) -> ModelType | None:
        """Universal method to get an object by its ID."""
        query = select(self.model).where(self.model.id == obj_id)

        if is_active is not None:
            query = query.where(self.model.is_active == is_active)

        return (await session.execute(query)).scalars().first()

    async def get_multi(
        self,
        session: AsyncSession,
        is_active: bool | None = None,
    ) -> list[ModelType]:
        """Universal method to get all objects of the specified model."""
        query = select(self.model)

        if is_active is not None:
            query = query.where(self.model.is_active == is_active)

        return (await session.execute(query)).scalars().all()

    async def create(
        self,
        obj_in: BaseModel,
        session: AsyncSession,
    ) -> ModelType:
        """Universal method to add a record to the database."""
        db_obj = self.model(**obj_in.model_dump())
        session.add(db_obj)
        await session.flush()
        return db_obj

    async def update(
        self,
        db_obj: ModelType,
        obj_in: BaseModel,
        session: AsyncSession,
    ) -> ModelType:
        """Universal method to update a record by its ID."""
        update_data = obj_in.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(db_obj, field, value)

        await session.flush()
        return db_obj

    async def remove(
        self,
        db_obj: ModelType,
        session: AsyncSession,
    ) -> ModelType:
        """Universal method to deactivate a record."""
        db_obj.is_active = False
        await session.flush()
        return db_obj
