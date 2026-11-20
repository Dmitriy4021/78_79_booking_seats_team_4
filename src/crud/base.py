from collections.abc import Sequence
from typing import Any
from uuid import UUID

from loguru import logger
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.base_model import Base

# TODO: anything else?
SENSITIVE_FIELDS = frozenset({'password', 'password_hash', 'token'})
REDACTED = '***'

CREATED_LOG_MESSAGE = 'Created record in table "{}": id={}, params={}'
UPDATED_LOG_MESSAGE = 'Updated record in table "{}": id={}, changes={}'


def sanitize_for_logs(values: dict[str, Any]) -> dict[str, Any]:
    """Make field values safe to log.

    * Sensitive fields are replaced with ``***``;
    * Binary values (e.g. images) are replaced with their size;
    * Other things are logged as is.
    """
    result: dict[str, Any] = {}
    for name, value in values.items():
        if name in SENSITIVE_FIELDS:
            result[name] = REDACTED
        elif isinstance(value, bytes | bytearray | memoryview):
            result[name] = f'<{len(value)} bytes>'
        else:
            result[name] = value
    return result


class CRUDBase[ModelT: Base]:
    """Universal base CRUD class for performing common operations."""

    def __init__(self, model: type[ModelT]) -> None:
        self.model = model

    async def get(
        self, obj_id: int | UUID, session: AsyncSession, is_active: bool | None = None
    ) -> ModelT | None:
        """Retrieve a model instance by ID."""
        query = select(self.model).where(self.model.id == obj_id)

        if is_active is not None:
            query = query.where(self.model.is_active == is_active)

        return (await session.execute(query)).scalars().first()

    async def get_multi(
        self,
        session: AsyncSession,
        is_active: bool | None = None,
    ) -> Sequence[ModelT]:
        """Universal method to get all objects of the specified model."""
        query = select(self.model)

        if is_active is not None:
            query = query.where(self.model.is_active == is_active)

        return (await session.execute(query)).scalars().all()

    async def create(
        self,
        obj_in: BaseModel,
        session: AsyncSession,
    ) -> ModelT:
        """Universal method to add a record to the database."""
        db_obj = self.model(**obj_in.model_dump())
        session.add(db_obj)
        await session.flush()
        logger.info(
            CREATED_LOG_MESSAGE, self.model.__tablename__, db_obj.id, sanitize_for_logs(obj_in.model_dump())
        )
        return db_obj

    async def update(
        self,
        db_obj: ModelT,
        obj_in: BaseModel,
        session: AsyncSession,
    ) -> ModelT:
        """Universal method to update a record by its ID."""
        update_data = obj_in.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(db_obj, field, value)

        await session.flush()
        logger.info(UPDATED_LOG_MESSAGE, self.model.__tablename__, db_obj.id, sanitize_for_logs(update_data))
        return db_obj
