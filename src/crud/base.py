from typing import Any

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class CRUDBase[ModelType]:
    """Универсальный базовый CRUD-класс для выполнения типовых операций."""

    def __init__(self, model: type[ModelType]) -> None:
        self.model = model

    async def get(
        self,
        obj_id: Any,
        session: AsyncSession,
    ) -> ModelType | None:
        """Универсальный метод для получения объекта по его id."""
        db_obj = await session.execute(select(self.model).where(self.model.id == obj_id))
        return db_obj.scalars().first()

    async def get_multi(
        self,
        session: AsyncSession,
    ) -> list[ModelType]:
        """Универсальный метод для получения всех объектов заданной модели."""
        db_objs = await session.execute(select(self.model))
        return db_objs.scalars().all()

    async def create(
        self,
        obj_in: BaseModel,
        session: AsyncSession,
    ) -> ModelType:
        """Универсальный метод для добавления записи в базу."""
        obj_in_data = obj_in.model_dump()
        db_obj = self.model(**obj_in_data)
        session.add(db_obj)
        await session.commit()
        await session.refresh(db_obj)
        return db_obj

    async def update(
        self,
        db_obj: ModelType,
        obj_in: BaseModel,
        session: AsyncSession,
    ) -> ModelType:
        """Универсальный метод для обновления записи по id."""
        update_data = obj_in.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(db_obj, field, value)

        session.add(db_obj)
        await session.commit()
        await session.refresh(db_obj)
        return db_obj

    async def remove(
        self,
        db_obj: ModelType,
        session: AsyncSession,
    ) -> ModelType:
        """Универсальный метод для удаления записи из базы."""
        await session.delete(db_obj)
        await session.commit()
        return db_obj
