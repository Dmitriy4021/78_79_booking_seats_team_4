from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.cafe import Cafe

from core.base_model import Base


class Table(Base):
    """Модель столика в кафе."""

    cafe_id: Mapped[int] = mapped_column(
        ForeignKey('cafes.id'),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(
        String(),
        nullable=True,
    )
    seat_number: Mapped[int] = mapped_column(Integer, nullable=False)

    cafe: Mapped['Cafe'] = relationship()
