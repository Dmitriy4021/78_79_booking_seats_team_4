import datetime as dt

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.base_model import Base
from core.constants import REMINDER_DISABLED
from core.enums import BookingStatus
from core.settings import settings
from models.cafe import Cafe
from models.table import Table
from models.time_slot import TimeSlot
from models.user import User


class Booking(Base):
    """Booking model."""

    __table_args__ = (
        CheckConstraint(
            sqltext=f'remind_before_minutes >= {REMINDER_DISABLED}',
            name='remind_before_minutes_non_negative',
        ),
        Index('ix_bookings_user_id_booking_date', 'user_id', 'booking_date'),
        Index('ix_bookings_cafe_id', 'cafe_id'),
    )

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
    booking_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name='booking_status'),
        nullable=False,
    )
    remind_before_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=lambda: settings.reminder_default_minutes,
        server_default='60',
    )
    reminder_sent_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    tables_slots: Mapped[list['BookingTableSlot']] = relationship(
        back_populates='booking',
    )

    user: Mapped['User'] = relationship()
    cafe: Mapped['Cafe'] = relationship()


class BookingTableSlot(Base):
    """A table and time slot pair for a booking."""

    __table_args__ = (
        UniqueConstraint(
            'booking_id',
            'table_id',
            'slot_id',
            name='unique_booking_table_slot',
        ),
        Index('ix_bookingtableslots_table_id', 'table_id'),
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
