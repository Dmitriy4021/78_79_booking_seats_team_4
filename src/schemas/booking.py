import datetime as dt
from typing import Annotated

from pydantic import AfterValidator, ConfigDict, Field, PositiveInt, ValidationInfo, field_validator
from pydantic.json_schema import SkipJsonSchema

from core.constants import BOOKING_TIMEZONE, MINUTES_IN_HOUR, MIN_BOOKING_TABLE_SLOTS, REMINDER_DISABLED
from core.enums import BookingStatus
from core.settings import settings
from schemas.base import BaseSchema
from schemas.cafe import CafeShortInfo
from schemas.table import TableShortInfo
from schemas.time_slot import TimeSlotShortInfo
from schemas.user import UserShortInfo
from schemas.validators import validate_not_none

DUPLICATE_TABLE_SLOTS_ERROR = 'Duplicate table-slot pairs found in the booking: {pairs}.'
PAST_BOOKING_DATE_ERROR = (
    'Booking date {booking_date} is in the past. The earliest allowed date is {minimum_date}.'
)


def validate_booking_date(booking_date: dt.date) -> dt.date:
    """Reject past booking dates in the booking timezone."""
    current_date = dt.datetime.now(BOOKING_TIMEZONE).date()

    if booking_date < current_date:
        raise ValueError(
            PAST_BOOKING_DATE_ERROR.format(
                booking_date=booking_date,
                minimum_date=current_date,
            )
        )

    return booking_date


class BookingTableSlot(BaseSchema):
    """A table and time slot pair for a booking."""

    table_id: int
    slot_id: int


def validate_tables_slots(tables_slots: list[BookingTableSlot]) -> list[BookingTableSlot]:
    """Reject duplicate table-slot pairs."""
    seen_pairs: set[tuple[int, int]] = set()
    duplicate_pairs: set[tuple[int, int]] = set()

    for table_slot in tables_slots:
        pair = (table_slot.table_id, table_slot.slot_id)

        if pair in seen_pairs:
            duplicate_pairs.add(pair)

        seen_pairs.add(pair)

    if duplicate_pairs:
        pair_descriptions = (
            f'(table_id={table_id}, slot_id={slot_id})' for table_id, slot_id in sorted(duplicate_pairs)
        )
        formatted_pairs = ', '.join(pair_descriptions)
        raise ValueError(DUPLICATE_TABLE_SLOTS_ERROR.format(pairs=formatted_pairs))

    return tables_slots


RemindBeforeMinutes = Annotated[
    int,
    Field(
        ge=REMINDER_DISABLED,
        le=settings.reminder_max_minutes,
        description='How many minutes before the start to remind the booking owner (0 - do not remind).',
    ),
]

BookingTableSlots = Annotated[
    list[BookingTableSlot], Field(min_length=MIN_BOOKING_TABLE_SLOTS), AfterValidator(validate_tables_slots)
]


class BookingCreate(BaseSchema):
    """Input data for creating a booking."""

    cafe_id: int
    tables_slots: BookingTableSlots
    booking_date: Annotated[
        dt.date,
        AfterValidator(validate_booking_date),
    ]
    guest_number: PositiveInt
    note: str | None = None
    remind_before_minutes: RemindBeforeMinutes = Field(
        default_factory=lambda: settings.reminder_default_minutes,
        examples=[MINUTES_IN_HOUR],
    )


class BookingUpdate(BaseSchema):
    """Input data for partially updating a booking.

    Fields may be omitted but cannot explicitly contain null.
    model_dump(exclude_unset=True) includes only explicitly supplied fields.
    Date restrictions depend on access rights and are checked by the service.
    """

    tables_slots: BookingTableSlots | SkipJsonSchema[None] = Field(default_factory=lambda: None)
    booking_date: dt.date | SkipJsonSchema[None] = Field(default_factory=lambda: None)
    guest_number: PositiveInt | SkipJsonSchema[None] = Field(default_factory=lambda: None)
    note: str | SkipJsonSchema[None] = Field(default_factory=lambda: None)
    status: BookingStatus | SkipJsonSchema[None] = Field(default_factory=lambda: None)
    is_active: bool | SkipJsonSchema[None] = Field(default_factory=lambda: None)
    remind_before_minutes: RemindBeforeMinutes | SkipJsonSchema[None] = Field(default_factory=lambda: None)

    @field_validator(
        'tables_slots',
        'booking_date',
        'guest_number',
        'note',
        'status',
        'is_active',
        'remind_before_minutes',
        mode='before',
    )
    @classmethod
    def reject_null_fields(cls, booking_field_value: object, validation_info: ValidationInfo) -> object:
        """Reject explicit null values while allowing omitted fields."""
        return validate_not_none(booking_field_value, validation_info)


class BookingTableSlotShortInfo(BaseSchema):
    """Table and time slot information returned with a booking."""

    table: TableShortInfo
    slot: TimeSlotShortInfo

    model_config = ConfigDict(from_attributes=True)


class BookingInfo(BaseSchema):
    """Booking information returned by the API."""

    id: int
    guest_number: int
    status: BookingStatus
    booking_date: dt.date
    cafe: CafeShortInfo
    user: UserShortInfo
    tables_slots: list[BookingTableSlotShortInfo]
    remind_before_minutes: int
    is_active: bool
    created_at: dt.datetime
    updated_at: dt.datetime
    note: str

    model_config = ConfigDict(from_attributes=True)

    @field_validator('note', mode='before')
    @classmethod
    def normalize_note(cls, note: object) -> object:
        """Convert an absent booking note to an empty response string."""
        if note is None:
            return ''
        return note
