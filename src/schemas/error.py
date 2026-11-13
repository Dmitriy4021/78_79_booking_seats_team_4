"""Schema of the error responses."""

from schemas.base import BaseSchema


class CustomError(BaseSchema):
    """Body of every error response.

    Attributes
    ----------
    code
        The HTTP status code.
    message
        Description of what went wrong.
    """

    code: int
    message: str
