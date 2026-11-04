from enum import StrEnum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from core.base_model import Base


class UserRole(StrEnum):
    """Roles of the system users."""

    ADMIN = 'ADMIN'
    MANAGER = 'MANAGER'
    USER = 'USER'


class User(Base):
    """User."""

    username: Mapped[str] = mapped_column(String())
