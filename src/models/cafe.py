import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.base_model import Base
from core.constants import (
    CAFE_ADDRESS_MAX_LENGTH,
    CAFE_NAME_MAX_LENGTH,
    CAFE_PHONE_MAX_LENGTH,
)

if TYPE_CHECKING:
    from models.user import User

cafe_managers = Table(
    'cafe_managers',
    Base.metadata,
    Column(
        'cafe_id',
        ForeignKey('cafes.id', ondelete='CASCADE'),
        primary_key=True,
    ),
    Column(
        'manager_id',
        ForeignKey('users.id', ondelete='CASCADE'),
        primary_key=True,
    ),
)


class Cafe(Base):
    """Cafe model."""

    name: Mapped[str] = mapped_column(
        String(length=CAFE_NAME_MAX_LENGTH),
        nullable=False
    )
    address: Mapped[str] = mapped_column(
        String(length=CAFE_ADDRESS_MAX_LENGTH),
        nullable=False
    )
    phone: Mapped[str] = mapped_column(
        String(length=CAFE_PHONE_MAX_LENGTH),
        nullable=False
    )
    description: Mapped[str | None] = mapped_column(String(), nullable=True)
    photo_id: Mapped[uuid.UUID | None] = mapped_column(UUID, nullable=True)
    managers: Mapped[list['User']] = relationship(
        secondary=cafe_managers,
        back_populates='managed_cafes',
    )

    def __repr__(self) -> str:
        return (
            f'{super().__repr__()} '
            f'name={self.name}, '
            f'address={self.address}'
        )
