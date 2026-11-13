from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.base_model import Base
from core.constants import (
    USER_EMAIL_MAX_LENGTH,
    USER_ENUM_DEFAULT_LENGTH,
    USER_HASHED_PASSWORD_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
    USER_PHONE_MAX_LENGTH,
    USER_TELEGRAM_MAX_LENGTH,
)
from core.enums import UserRole

if TYPE_CHECKING:
    from models.cafe import Cafe


class User(Base):
    """User."""

    __table_args__ = (
        CheckConstraint(
            sqltext='email IS NOT NULL OR phone IS NOT NULL',
            name='email_or_phone_required_to_be_filled',
        ),
    )
    username: Mapped[str] = mapped_column(String(length=USER_NAME_MAX_LENGTH))
    password_hash: Mapped[str] = mapped_column(String(length=USER_HASHED_PASSWORD_MAX_LENGTH), nullable=False)
    email: Mapped[str | None] = mapped_column(
        String(length=USER_EMAIL_MAX_LENGTH), unique=True, nullable=True
    )
    phone: Mapped[str | None] = mapped_column(
        String(length=USER_PHONE_MAX_LENGTH), unique=True, nullable=True
    )
    tg_id: Mapped[str | None] = mapped_column(String(USER_TELEGRAM_MAX_LENGTH), unique=True, nullable=True)
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name='user_role',
            native_enum=False,
            length=USER_ENUM_DEFAULT_LENGTH,
            values_callable=lambda roles: [role.value for role in roles],
        ),
        default=UserRole.USER,
        server_default=UserRole.USER,
    )

    managed_cafes: Mapped[list['Cafe']] = relationship(
        secondary='cafe_managers',
        back_populates='managers',
    )

    def __repr__(self) -> str:
        return f'{super().__repr__()} with username: {self.username}'
