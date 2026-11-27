import re
from datetime import datetime as dt
from string import ascii_lowercase, digits
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    TypeAdapter,
    ValidationInfo,
    field_validator,
    model_validator,
)

from core import constants as const
from core.enums import UserRole
from schemas.base import BaseSchema
from schemas.validators import (
    check_forbidden_words,
    check_repetative_char,
    validate_not_none,
    validate_phone_number,
)

USER_INVALID_EMAIL_OR_PHONE_ERROR = 'Invalid email or phone'
USER_INVALID_USERNAME_ERROR = 'Invalid username'
USER_INVALID_PASSWORD_ERROR = 'Invalid password'

RESERVED_USERNAMES = frozenset(('root', 'admin', 'moderator', 'support', 'me', 'manager'))
INSECURE_PASSWORD_WORDS = ('qwerty', 'password', 'booking', 'table', 'manager', 'root', 'admin')
FIELDS_CAN_NOT_BE_PASSWORD = ('email', 'username', 'phone', 'tg_id')
CHARS_SEQUENCE = ascii_lowercase + digits


PhoneNumber = Annotated[
    str,
    AfterValidator(validate_phone_number),
    Field(examples=['+79991234567', '89991234567']),
]
EmailField = Annotated[EmailStr, StringConstraints(max_length=const.USER_EMAIL_MAX_LENGTH)]
EmailAdapter = TypeAdapter(EmailStr)
Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=const.USER_NAME_MIN_LENGTH,
        max_length=const.USER_NAME_MAX_LENGTH,
    ),
]
Password = Annotated[
    str,
    StringConstraints(
        min_length=const.USER_PASSWORD_MIN_LENGTH,
        max_length=const.USER_PASSWORD_MAX_LENGTH,
    ),
]


class UserBaseSchema(BaseSchema):
    """Base schema for User schemas."""

    username: Username | None = None
    password: Password | None = None
    email: EmailField | None = None
    phone: PhoneNumber | None = None
    tg_id: str | None = Field(None, max_length=const.USER_TELEGRAM_MAX_LENGTH)

    @field_validator('username', mode='after')
    @classmethod
    def validate_username(cls, username: str) -> str:
        """Validate and normalize username."""
        if not re.fullmatch(const.USER_USERNAME_PATTERN, username):
            raise ValueError(USER_INVALID_USERNAME_ERROR)

        username = username.lower()
        if username in RESERVED_USERNAMES:
            raise ValueError(USER_INVALID_USERNAME_ERROR)

        return username

    @model_validator(mode='after')
    def validate_password(self) -> Self:
        """Validate password."""
        if self.password is None:
            return self

        data = self.model_dump(exclude_none=True)
        entered_values = [value for field, value in data.items() if field in FIELDS_CAN_NOT_BE_PASSWORD]

        check_forbidden_words(self.password, entered_values + list(INSECURE_PASSWORD_WORDS))

        check_repetative_char(self.password)

        return self


class UserUpdate(UserBaseSchema):
    """Pydantic schema made to update User info."""

    role: UserRole | None = None
    is_active: bool = True

    @field_validator('username', 'password', 'role', mode='before')
    @classmethod
    def reject_null_field(cls, user_field_info: object, validation_info: ValidationInfo) -> object:
        """Exclude null value is passed in required fields."""
        return validate_not_none(user_field_info, validation_info)


class UserCreate(UserBaseSchema):
    """Pydantic schema with required username and password fields."""

    username: Username
    password: Password

    @model_validator(mode='after')
    def check_email_or_phone_fields_filled(self) -> Self:
        """Check email or phone number is filled by User."""
        if not (self.email or self.phone):
            raise ValueError(USER_INVALID_EMAIL_OR_PHONE_ERROR)
        return self


class UserShortInfo(BaseSchema):
    """Pydantic schema to show shortened User info."""

    id: int
    username: str
    email: str | None = None
    phone: str | None = None
    tg_id: str | None = None

    model_config = ConfigDict(from_attributes=True)


class UserInfo(UserShortInfo):
    """Pydantic schema to show full info about User."""

    role: UserRole
    is_active: bool
    created_at: dt
    updated_at: dt


class AuthData(BaseSchema):
    """Pydantic schema for User authentication."""

    login: EmailStr | PhoneNumber
    password: Password

    @field_validator('login', mode='after')
    @classmethod
    def validate_login(cls, login: str) -> str:
        """Check login is email or phone number."""
        if '@' in login:
            return EmailAdapter.validate_python(login)
        return validate_phone_number(login)


class TokenData(BaseSchema):
    """Schema needed to return encoded JWT after authentication."""

    access_token: str
    token_type: str = 'bearer'

    model_config = ConfigDict(from_attributes=True)
