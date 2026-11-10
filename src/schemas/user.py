from datetime import datetime as dt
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

from models.user import UserRole
from schemas.base import BaseSchema
from schemas.validators import validate_phone_number

import core.constants as const

USER_INVALID_EMAIL_OR_PHONE_ERROR = 'Invalid email or phone'

PhoneNumber = Annotated[str, AfterValidator(validate_phone_number)]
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


class UserUpdate(UserBaseSchema):
    """Pydantic schema made to update User info."""

    role: UserRole | None = None
    is_active: bool | None = None

    @field_validator('username', 'password', 'is_active', 'role', mode='before')
    @classmethod
    def reject_null_field(cls, user_field_info: object, validation_info: ValidationInfo) -> object:
        """Exclude null value is passed in required fields."""
        if user_field_info is None:
            field_name = validation_info.field_name
            raise ValueError(const.SCHEMAS_NULL_FIELD_ERROR.format(field_name=field_name))
        return user_field_info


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
            return EmailAdapter.validate_python(object=login)
        return validate_phone_number(login)
