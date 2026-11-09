from datetime import datetime
from uuid import UUID

from pydantic import (
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
)

from schemas.base import BaseSchema

from core.constants import (
    CAFE_ADDRESS_MAX_LENGTH,
    CAFE_ADDRESS_MIN_LENGTH,
    CAFE_NAME_MAX_LENGTH,
    CAFE_NAME_MIN_LENGTH,
    CAFE_PHONE_MAX_LENGTH,
    CAFE_PHONE_MIN_LENGTH,
)

NULL_CAFE_FIELD_ERROR = 'Field {field_name} must not be null.'


class CafeBase(BaseSchema):
    """Base cafe schema."""

    name: str | None = Field(
        None,
        min_length=CAFE_NAME_MIN_LENGTH,
        max_length=CAFE_NAME_MAX_LENGTH
    )
    address: str | None = Field(
        None,
        min_length=CAFE_ADDRESS_MIN_LENGTH,
        max_length=CAFE_ADDRESS_MAX_LENGTH
    )
    phone: str | None = Field(
        None,
        min_length=CAFE_PHONE_MIN_LENGTH,
        max_length=CAFE_PHONE_MAX_LENGTH
    )
    description: str | None = None
    photo_id: UUID | None = None


class CafeCreate(CafeBase):
    """Schema for creating a cafe."""

    name: str = Field(
        ...,
        min_length=CAFE_NAME_MIN_LENGTH,
        max_length=CAFE_NAME_MAX_LENGTH
    )
    address: str = Field(
        ...,
        min_length=CAFE_ADDRESS_MIN_LENGTH,
        max_length=CAFE_ADDRESS_MAX_LENGTH
    )
    phone: str = Field(
        ...,
        min_length=CAFE_PHONE_MIN_LENGTH,
        max_length=CAFE_PHONE_MAX_LENGTH
    )
    managers_id: list[int]


class CafeUpdate(CafeBase):
    """Schema for partially updating a cafe."""

    is_active: bool | None = None

    @field_validator('name', 'address', 'phone', 'is_active', mode='before')
    @classmethod
    def reject_null_fields(
        cls,
        cafe_field_value: object,
        validation_info: ValidationInfo,
    ) -> object:
        """Reject null values for required cafe fields."""
        if cafe_field_value is None:
            field_name = validation_info.field_name
            raise ValueError(
                NULL_CAFE_FIELD_ERROR.format(field_name=field_name)
            )
        return cafe_field_value


class CafeShortInfo(CafeBase):
    """Schema for short cafe information."""

    id: int
    name: str = Field(
        ...,
        min_length=CAFE_NAME_MIN_LENGTH,
        max_length=CAFE_NAME_MAX_LENGTH
    )
    address: str = Field(
        ...,
        min_length=CAFE_ADDRESS_MIN_LENGTH,
        max_length=CAFE_ADDRESS_MAX_LENGTH
    )
    phone: str = Field(
        ...,
        min_length=CAFE_PHONE_MIN_LENGTH,
        max_length=CAFE_PHONE_MAX_LENGTH
    )

    model_config = ConfigDict(from_attributes=True)


class CafeInfo(CafeShortInfo):
    """Schema with full cafe information."""

    # managers: list['UserShortInfo'] # каждый менеджер
    is_active: bool
    created_at: datetime
    updated_at: datetime
