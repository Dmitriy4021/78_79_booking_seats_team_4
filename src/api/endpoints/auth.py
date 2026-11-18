from fastapi import APIRouter, status

from dependencies.services import UserServiceDep
from schemas.error import CustomError
from schemas.user import AuthData, TokenData

router = APIRouter()


@router.post(
    '/login',
    summary='User Authentication',
    status_code=status.HTTP_200_OK,
    response_model=TokenData,
    responses={
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            'model': CustomError,
            'description': ('422: Bad Request - Bad credentials'),
        }
    },
)
async def authenticate_user(service: UserServiceDep, schema: AuthData) -> TokenData:
    """Authenticate user with email or phone and password."""
    return await service.authenticate(schema=schema)
