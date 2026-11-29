from datetime import time

from sqlalchemy import ForeignKey, Index, String, Time, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.base_model import Base
from models.cafe import Cafe


class TimeSlot(Base):
    """Booking time slot model."""

    __table_args__ = (
        Index(
            'unique_active_time_slot_per_cafe',
            'cafe_id',
            'start_time',
            unique=True,
            postgresql_where=text('is_active IS TRUE'),
        ),
    )

    cafe_id: Mapped[int] = mapped_column(
        ForeignKey('cafes.id'),
        nullable=False,
    )
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    description: Mapped[str | None] = mapped_column(
        String(),
        nullable=True,
    )

    cafe: Mapped['Cafe'] = relationship()
