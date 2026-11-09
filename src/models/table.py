from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.cafe import Cafe

from core.base_model import Base


class Table(Base):
    """Cafe table model."""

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

    def __repr__(self) -> str:
        return (
            f'{super().__repr__()} '
            f'cafe_id={self.cafe_id}, '
            f'seat_number={self.seat_number}'
        )
