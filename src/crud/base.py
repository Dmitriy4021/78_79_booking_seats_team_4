from collections.abc import Sequence
from typing import Any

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

    def __init__(
        self,
        model: type[ModelT],
    ) -> None:
        self.model = model

    async def get(
        self,
        attr_value: Any,
        session: AsyncSession,
        attr_name: str = 'id',
        is_active: bool | None = None,
    ) -> ModelT | None:
        """Retrieve the first model instance matching the specified attribute value.

        Build and execute a SELECT query filtering model instances by the
        specified attribute. Optionally, apply an additional filter based
        on the record's active status.

        Parameters
        ----------
        attr_value : Any
            Value used to search for a model instance.
        session : AsyncSession
            Asynchronous SQLAlchemy session used to execute the query.
        attr_name : str
            Name of the model attribute used for filtering. Defaults to 'id'.
        is_active : bool | None
            Record activity status. If None, no activity filtering is applied.
        """
        attr = getattr(self.model, attr_name)
        query = select(self.model).where(attr == attr_value)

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
