from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.base_model import Base
from crud.base import CRUDBase
from exceptions.base import AppError, BadRequestError, NotFoundError

DUPLICATE_FIELD_ERROR = '{field_name} with value "{value}" already exists.'
OBJECT_NOT_FOUND_ERROR = 'Object {model_name} with ID:{obj_id} not found in DB.'


async def check_duplicate(
    session: AsyncSession,
    model: type[Base],
    field_name: str,
    value: Any,
    obj_id: int | UUID | None = None,
) -> None:
    """Check whether a value already exists in the database."""
    if value is None:
        return

    field = getattr(model, field_name)

    query = select(model).where(field == value)

    if obj_id is not None:
        query = query.where(model.id != obj_id)

    result = await session.execute(query)
    obj = result.scalars().first()

    if obj is not None:
        raise BadRequestError(
            DUPLICATE_FIELD_ERROR.format(
                field_name=field_name,
                value=value,
            )
        )


async def get_object_or_error[ModelType](
    session: AsyncSession,
    crud: CRUDBase[ModelType],
    obj_id: int | UUID,
    is_active: bool | None = True,
    *,
    error_type: type[AppError] = NotFoundError,
) -> ModelType:
    """Get an object by its ID or raise the selected application error.

    By default, retrieve only active records and raise NotFoundError if no
    record matches. Pass BadRequestError when an unavailable resource is an
    invalid booking parameter. Set is_active=None to include inactive records.
    """
    obj = await crud.get(obj_id, session, is_active=is_active)
    if obj is None:
        raise error_type(
            OBJECT_NOT_FOUND_ERROR.format(
                model_name=crud.model.__name__,
                obj_id=obj_id,
            )
        )

    return obj
