"""Schema of the error responses."""

from schemas.base import BaseSchema


class CustomError(BaseSchema):
    """Error response containing the HTTP status code and a human-readable message."""

    code: int
    message: str
