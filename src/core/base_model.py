import datetime as dt
import uuid

from sqlalchemy import BOOLEAN, UUID, DateTime, Integer, func
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

from utils.common import utcnow


class PreBase(DeclarativeBase):
    """Base class for all tables."""


class CommonBase(PreBase):
    """Abstract class with the fields every table has, except the primary key.

    .. warning::

        It's not recommended to inherit from this class directly: use ``Base`` (integer id) or
        ``UUIDBase`` (UUID4 id).
    """

    __abstract__ = True

    @classmethod
    @declared_attr.directive
    def __tablename__(cls) -> str:
        """Table name derived from the class name."""
        return f'{cls.__name__.lower()}s'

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

    def __repr__(self) -> str:
        return f'{type(self).__name__} is_active={self.is_active}'


class Base(CommonBase):
    """Abstract class for tables with an integer primary key."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        sort_order=-1,
    )

    def __repr__(self) -> str:
        return f'{super().__repr__()} with id={self.id}'


class UUIDBase(CommonBase):
    """Abstract class for tables with a UUID4 primary key.

    Currently the project's spec requires it from ``media`` table only.
    """

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        UUID,
        primary_key=True,
        default=uuid.uuid4,
        sort_order=-1,
    )

    def __repr__(self) -> str:
        return f'{super().__repr__()} with UUID={self.id}'
