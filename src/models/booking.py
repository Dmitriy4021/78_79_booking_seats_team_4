from datetime import date

from sqlalchemy import (
    Date,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.cafe import Cafe
from models.table import Table
from models.time_slot import TimeSlot
from models.user import User

from core.base_model import Base
from core.enum import BookingStatus


class Booking(Base):
    """Booking model."""

    user_id: Mapped[int] = mapped_column(
        ForeignKey('users.id'),
        nullable=False,
    )
    cafe_id: Mapped[int] = mapped_column(
        ForeignKey('cafes.id'),
        nullable=False,
    )
    guest_number: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(String(), nullable=True)
    booking_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name='booking_status'),
        nullable=False,
    )
    tables_slots: Mapped[list['BookingTableSlot']] = relationship(
        back_populates='booking',
    )

    user: Mapped['User'] = relationship()
    cafe: Mapped['Cafe'] = relationship()

    def __repr__(self) -> str:
        return (
            f'{super().__repr__()} '
            f'user_id={self.user_id}, '
            f'cafe_id={self.cafe_id}, '
            f'guest_number={self.guest_number}, '
            f'booking_date={self.booking_date}, '
            f'status={self.status}'
        )


class BookingTableSlot(Base):
    """A table and time slot pair for a booking."""

    __table_args__ = (
        UniqueConstraint(
            'booking_id',
            'table_id',
            'slot_id',
            name='unique_booking_table_slot',
        ),
    )

    booking_id: Mapped[int] = mapped_column(
        ForeignKey('bookings.id'),
        nullable=False,
    )
    table_id: Mapped[int] = mapped_column(
        ForeignKey('tables.id'),
        nullable=False,
    )
    slot_id: Mapped[int] = mapped_column(
        ForeignKey('timeslots.id'),
        nullable=False,
    )

    booking: Mapped['Booking'] = relationship(
        back_populates='tables_slots',
    )
    table: Mapped['Table'] = relationship()
    slot: Mapped['TimeSlot'] = relationship()

    def __repr__(self) -> str:
        return (
            f'{super().__repr__()} '
            f'booking_id={self.booking_id}, '
            f'table_id={self.table_id}, '
            f'slot_id={self.slot_id}'
        )
