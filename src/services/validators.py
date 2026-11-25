from collections.abc import Collection
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.base_model import Base
from core.enums import UserRole
from crud.base import CRUDBase
from exceptions.base import (
    AppError,
    BadRequestError,
    ForbiddenError,
    NotFoundError,
    UnprocessableError,
)
from models.user import User
from schemas.base import BaseSchema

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


async def get_object_or_error[ModelType: Base](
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


def check_user_rights(
    current_user: User, db_obj: Base, rules: dict[str, Any], schema: BaseSchema | None = None
) -> None:
    """Check User rights to perform action to object."""
    checking_attr = rules['service_attributes'].get('checking_field')
    has_access = getattr(db_obj, checking_attr) in rules[current_user.role].get('has_access')

    if not has_access:
        raise ForbiddenError

    if schema is not None:
        data = schema.model_dump(exclude_none=True, exclude_unset=True)
        check_forbidden_fields(rules[current_user.role].get('forbidden_fields'), data)


def check_forbidden_fields(forbidden_fields: Collection[str] | None, data: dict[str, Any]) -> None:
    """Check forbidden field in data exists."""
    if not forbidden_fields:
        return

    for field in forbidden_fields:
        if field in data.keys():
            raise ForbiddenError


def validate_cafe_managers(
    managers: list[User],
    manager_ids: list[int],
) -> None:
    """Validate users assigned as cafe managers."""
    if len(managers) != len(set(manager_ids)):
        raise UnprocessableError('One or more managers do not exist.')

    for manager in managers:
        if manager.role != UserRole.MANAGER or not manager.is_active:
            raise UnprocessableError('All cafe managers must have MANAGER role and be active.')


def is_deactivation_transition(current_is_active: bool, requested_is_active: bool | None) -> bool:
    """Return whether is_active changes from True to False."""
    return current_is_active and requested_is_active is False
