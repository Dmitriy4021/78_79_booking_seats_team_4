from datetime import datetime

from pydantic import (
    ConfigDict,
    PositiveInt,
    ValidationInfo,
    field_validator,
)

from schemas.base import BaseSchema
from schemas.cafe import CafeShortInfo
from schemas.validators import validate_not_none


class TableBase(BaseSchema):
    """Base table schema."""

    description: str | None = None
    seat_number: PositiveInt | None = None


class TableCreate(TableBase):
    """Schema for creating a table."""

    seat_number: PositiveInt


class TableUpdate(TableBase):
    """Schema for partially updating a table."""

    is_active: bool | None = None

    @field_validator('seat_number', 'is_active', mode='before')
    @classmethod
    def reject_null_fields(
        cls,
        table_field_value: object,
        validation_info: ValidationInfo,
    ) -> object:
        """Reject null values for required table fields."""
        return validate_not_none(table_field_value, validation_info)


class TableShortInfo(TableBase):
    """Schema for short table information."""

    id: int
    seat_number: PositiveInt

    model_config = ConfigDict(from_attributes=True)


class TableInfo(TableShortInfo):
    """Schema for full table information."""

    cafe: CafeShortInfo
    is_active: bool
    created_at: datetime
    updated_at: datetime
