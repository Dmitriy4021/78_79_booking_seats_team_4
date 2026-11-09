from http import HTTPStatus
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def check_duplicate(
    session: AsyncSession,
    model: type,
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
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST,
            detail=f'{field_name} with value "{value}" already exists.',
        )


async def check_object_exists[ModelType](
    session: AsyncSession,
    model: type[ModelType],
    obj_id: int | UUID,
) -> ModelType:
    """Check whether an object exists in the database by its ID."""
    result = await session.execute(select(model).where(model.id == obj_id))
    obj = result.scalars().first()
    if obj is None:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f'Object {model.__name__} with ID:{obj_id} not found in DB',
        )

    return obj
