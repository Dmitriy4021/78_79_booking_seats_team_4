import re

from pydantic import ValidationInfo

from core.constants import SCHEMAS_NULL_FIELD_ERROR, USER_PHONE_PATTERN

USER_PHONE_FORMAT_ERROR = (
    'Phone number must contain only digits, may start with + and have at least 1 character and up to 15.'
)


def validate_phone_number(phone_number: str) -> str:
    """Exclude not valid phone number with non-digits and other chars."""
    if not re.fullmatch(USER_PHONE_PATTERN, phone_number):
        raise ValueError(USER_PHONE_FORMAT_ERROR)
    return phone_number


def validate_not_none(value: object, info: ValidationInfo) -> object:
    """Reject explicitly provided null values."""
    if value is None:
        raise ValueError(SCHEMAS_NULL_FIELD_ERROR.format(field_name=info.field_name))
    return value
