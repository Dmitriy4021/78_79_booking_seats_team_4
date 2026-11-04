import datetime as dt

from sqlalchemy import BOOLEAN, Integer, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

from utils.common import utcnow


class PreBase(DeclarativeBase):
    """Base class for all tables."""


class Base(PreBase):
    """Abstract class with common fields."""

    __abstract__ = True

    @classmethod
    @declared_attr.directive
    def __tablename__(cls) -> str:
        """Table name derived from the class name."""
        return f'{cls.__name__.lower()}s'

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )
    is_active: Mapped[bool] = mapped_column(
        BOOLEAN,
        default=True,
        server_default='true',
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        server_default=func.now(),
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=utcnow,
        server_onupdate=func.now(),
    )
