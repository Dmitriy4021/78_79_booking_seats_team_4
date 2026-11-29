from fastapi import APIRouter, status

from api.responses import error_responses
from dependencies.services import UserServiceDep
from schemas.user import AuthData, TokenData

router = APIRouter()


@router.post(
    '/login',
    summary='Log in',
    description='Obtain a JWT using the email or phone and password of an active account.',
    status_code=status.HTTP_200_OK,
    response_model=TokenData,
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Bad request.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid credentials or request data.',
    }),
)
async def authenticate_user(service: UserServiceDep, schema: AuthData) -> TokenData:
    """Authenticate user with email or phone and password."""
    return await service.authenticate(schema=schema)
