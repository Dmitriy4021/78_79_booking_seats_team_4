from datetime import datetime, time
from typing import Self

from pydantic import (
    ConfigDict,
    ValidationInfo,
    field_validator,
    model_validator,
)

from schemas.base import BaseSchema
from schemas.cafe import CafeShortInfo
from schemas.validators import validate_not_none

ZERO_DURATION_TIME_SLOT_ERROR = (
    'Time slot start and end times must differ. Received start_time={start_time}, end_time={end_time}.'
)


class TimeSlotBase(BaseSchema):
    """Base time slot schema."""

    start_time: time | None = None
    end_time: time | None = None
    description: str | None = None


class TimeSlotCreate(TimeSlotBase):
    """Schema for creating a time slot."""

    start_time: time
    end_time: time

    @model_validator(mode='after')
    def validate_time_bounds(self) -> Self:
        """Validate that start and end times differ."""
        if self.start_time == self.end_time:
            raise ValueError(
                ZERO_DURATION_TIME_SLOT_ERROR.format(
                    start_time=self.start_time,
                    end_time=self.end_time,
                )
            )
        return self


class TimeSlotUpdate(TimeSlotBase):
    """Schema for partially updating a time slot."""

    is_active: bool | None = None

    @field_validator('start_time', 'end_time', 'is_active', mode='before')
    @classmethod
    def reject_null_fields(
        cls,
        time_slot_field_value: object,
        validation_info: ValidationInfo,
    ) -> object:
        """Reject null values for explicitly provided fields."""
        return validate_not_none(time_slot_field_value, validation_info)


class TimeSlotShortInfo(TimeSlotBase):
    """Schema for short time slot information."""

    id: int
    start_time: time
    end_time: time

    model_config = ConfigDict(from_attributes=True)


class TimeSlotInfo(TimeSlotShortInfo):
    """Schema for full time slot information."""

    cafe: CafeShortInfo
    is_active: bool
    created_at: datetime
    updated_at: datetime
