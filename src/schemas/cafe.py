from datetime import datetime
from uuid import UUID

from pydantic import (
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
)

from core.constants import (
    CAFE_ADDRESS_MAX_LENGTH,
    CAFE_ADDRESS_MIN_LENGTH,
    CAFE_NAME_MAX_LENGTH,
    CAFE_NAME_MIN_LENGTH,
    CAFE_PHONE_MAX_LENGTH,
    CAFE_PHONE_MIN_LENGTH,
)
from schemas.base import BaseSchema
from schemas.user import UserShortInfo
from schemas.validators import validate_not_none


class CafeBase(BaseSchema):
    """Base cafe schema."""

    name: str | None = Field(None, min_length=CAFE_NAME_MIN_LENGTH, max_length=CAFE_NAME_MAX_LENGTH)
    address: str | None = Field(None, min_length=CAFE_ADDRESS_MIN_LENGTH, max_length=CAFE_ADDRESS_MAX_LENGTH)
    phone: str | None = Field(None, min_length=CAFE_PHONE_MIN_LENGTH, max_length=CAFE_PHONE_MAX_LENGTH)
    description: str | None = None
    photo_id: UUID | None = None


class CafeCreate(CafeBase):
    """Schema for creating a cafe."""

    name: str = Field(..., min_length=CAFE_NAME_MIN_LENGTH, max_length=CAFE_NAME_MAX_LENGTH)
    address: str = Field(..., min_length=CAFE_ADDRESS_MIN_LENGTH, max_length=CAFE_ADDRESS_MAX_LENGTH)
    phone: str = Field(..., min_length=CAFE_PHONE_MIN_LENGTH, max_length=CAFE_PHONE_MAX_LENGTH)
    managers_id: list[int]

    @field_validator('photo_id', mode='before')
    @classmethod
    def reject_null_photo_id(cls, photo_id: object, validation_info: ValidationInfo) -> object:
        """Reject null photo_id."""
        return validate_not_none(photo_id, validation_info)


class CafeUpdate(CafeBase):
    """Schema for partially updating a cafe."""

    is_active: bool | None = None
    managers_id: list[int] | None = None

    @field_validator(
        'name',
        'address',
        'phone',
        'is_active',
        'managers_id',
        'photo_id',
        mode='before',
    )
    @classmethod
    def reject_null_fields(
        cls,
        cafe_field_value: object,
        validation_info: ValidationInfo,
    ) -> object:
        """Reject null values for required cafe fields."""
        return validate_not_none(cafe_field_value, validation_info)


class CafeShortInfo(CafeBase):
    """Schema for short cafe information."""

    id: int
    name: str = Field(..., min_length=CAFE_NAME_MIN_LENGTH, max_length=CAFE_NAME_MAX_LENGTH)
    address: str = Field(..., min_length=CAFE_ADDRESS_MIN_LENGTH, max_length=CAFE_ADDRESS_MAX_LENGTH)
    phone: str = Field(..., min_length=CAFE_PHONE_MIN_LENGTH, max_length=CAFE_PHONE_MAX_LENGTH)

    model_config = ConfigDict(from_attributes=True)


class CafeInfo(CafeShortInfo):
    """Schema with full cafe information."""

    managers: list['UserShortInfo']
    is_active: bool
    created_at: datetime
    updated_at: datetime
