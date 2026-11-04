from datetime import time
from models.cafe import Cafe
from sqlalchemy import String, Time, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.base_model import Base


class TimeSlot(Base):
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
