from datetime import datetime, time
from typing import Self

from pydantic import (
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from schemas.base import BaseSchema
from schemas.cafe import CafeShortInfo
from schemas.validators import validate_not_none, validate_time_slot_interval


class TimeSlotBase(BaseSchema):
    """Base time slot schema."""

    start_time: time | None = Field(default=None, examples=['19:00:00'])
    end_time: time | None = Field(default=None, examples=['20:00:00'])
    description: str | None = None


class TimeSlotCreate(TimeSlotBase):
    """Schema for creating a time slot."""

    start_time: time = Field(examples=['19:00:00'])
    end_time: time = Field(examples=['20:00:00'])

    @model_validator(mode='after')
    def validate_time_bounds(self) -> Self:
        """Validate time slot duration."""
        validate_time_slot_interval(self.start_time, self.end_time)
        return self


class TimeSlotUpdate(TimeSlotBase):
    """Schema for partially updating a time slot."""

    is_active: bool = True

    @field_validator('start_time', 'end_time', mode='before')
    @classmethod
    def reject_null_fields(cls, time_slot_field_value: object, validation_info: ValidationInfo) -> object:
        """Reject null values for explicitly provided fields."""
        return validate_not_none(time_slot_field_value, validation_info)


class TimeSlotShortInfo(TimeSlotBase):
    """Schema for short time slot information."""

    id: int
    start_time: time = Field(examples=['19:00:00'])
    end_time: time = Field(examples=['20:00:00'])

    model_config = ConfigDict(from_attributes=True)


class TimeSlotInfo(TimeSlotShortInfo):
    """Schema for full time slot information."""

    cafe: CafeShortInfo
    is_active: bool
    created_at: datetime
    updated_at: datetime
