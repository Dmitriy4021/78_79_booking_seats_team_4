from datetime import time

from sqlalchemy import ForeignKey, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.cafe import Cafe

from core.base_model import Base


class TimeSlot(Base):
    """Booking time slot model."""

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

    def __repr__(self) -> str:
        return (
            f'{super().__repr__()} '
            f'cafe_id={self.cafe_id}, '
            f'start_time={self.start_time}, '
            f'end_time={self.end_time}'
        )
