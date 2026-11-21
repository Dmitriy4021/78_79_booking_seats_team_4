from typing import Any

from fastapi import status
from pydantic import BaseModel

from schemas.error import CustomError


def error_responses(
    descriptions: dict[int, str], model: type[BaseModel] = CustomError
) -> dict[int | str, dict[str, Any]]:
    """Build OpenAPI response definitions for the given error descriptions."""
    return {code: {'model': model, 'description': text} for code, text in descriptions.items()}


# booking, cafe, tables, slots
AUTHENTICATED_ROUTER_RESPONSES = error_responses({
    status.HTTP_401_UNAUTHORIZED: 'Authentication required.',
    status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid request data.',
})
