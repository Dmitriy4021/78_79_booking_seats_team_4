from datetime import time

from sqlalchemy import ForeignKey, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.cafe import Cafe

from core.base_model import Base


class TimeSlot(Base):
    """Модель временного слота для бронирования."""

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
