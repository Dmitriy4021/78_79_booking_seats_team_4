from datetime import date, datetime
from zoneinfo import ZoneInfo

from pydantic import Field, PositiveInt, field_validator

from schemas.base import BaseSchema

from core.constants import BOOKING_TIMEZONE, MIN_BOOKING_TABLE_SLOTS

DUPLICATE_TABLE_SLOT_ERROR = (
    'The table-slot pair (table_id={table_id}, slot_id={slot_id}) is duplicated in the booking.'
)
PAST_BOOKING_DATE_ERROR = (
    'Booking date {booking_date} is in the past. The earliest allowed date is {minimum_date}.'
)


class BookingTableSlot(BaseSchema):
    """A table and time slot pair for a booking."""

    table_id: int
    slot_id: int


class BookingCreate(BaseSchema):
    """Input data for creating a booking."""

    cafe_id: int
    tables_slots: list[BookingTableSlot] = Field(min_length=MIN_BOOKING_TABLE_SLOTS)
    booking_date: date
    guest_number: PositiveInt
    note: str | None = None

    @field_validator('tables_slots')
    @classmethod
    def validate_tables_slots(
        cls,
        tables_slots: list[BookingTableSlot],
    ) -> list[BookingTableSlot]:
        """Reject duplicate table-slot pairs."""
        seen_pairs: set[tuple[int, int]] = set()

        for table_slot in tables_slots:
            table_id = table_slot.table_id
            slot_id = table_slot.slot_id
            pair = (table_id, slot_id)

            if pair in seen_pairs:
                raise ValueError(
                    DUPLICATE_TABLE_SLOT_ERROR.format(
                        table_id=table_id,
                        slot_id=slot_id,
                    )
                )

            seen_pairs.add(pair)

        return tables_slots

    @field_validator('booking_date')
    @classmethod
    def validate_booking_date(cls, booking_date: date) -> date:
        """Reject past booking dates in the booking timezone."""
        current_date = datetime.now(ZoneInfo(BOOKING_TIMEZONE)).date()

        if booking_date < current_date:
            raise ValueError(
                PAST_BOOKING_DATE_ERROR.format(
                    booking_date=booking_date,
                    minimum_date=current_date,
                )
            )

        return booking_date
