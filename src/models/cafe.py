import uuid

from sqlalchemy import UUID, String
from sqlalchemy.orm import Mapped, mapped_column

from core.base_model import Base

#from sqlalchemy import Column, ForeignKey, Table
#from sqlalchemy.orm import relationship

#cafe_managers = Table(
#    'cafe_managers',
#    Base.metadata,
#    Column('cafe_id', ForeignKey('cafes.id'), primary_key=True),
#    Column('user_id', ForeignKey('users.id'), primary_key=True),
#)


class Cafe(Base):
    """Модель кафе."""

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str | None] = mapped_column(String(), nullable=True)
    photo_id: Mapped[uuid.UUID | None] = mapped_column(UUID, nullable=True)
    #managers: Mapped[list['User']] = relationship(
    #    secondary=cafe_managers,
    #    back_populates='managed_cafes',
    #)  # models/user.py внутри класса User добавить
