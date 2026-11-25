from fastapi import APIRouter, status
from loguru import logger

from api.responses import error_responses
from dependencies.services import UserServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from models.user import User
from schemas.user import UserCreate, UserInfo, UserUpdate

router = APIRouter()


@router.post(
    '/',
    summary='Registration endpoint',
    status_code=status.HTTP_201_CREATED,
    response_model=UserInfo,
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Invalid request parameters or duplicate user data.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid request data.',
    }),
)
async def register_user(service: UserServiceDep, schema: UserCreate) -> User:
    """Register new user."""
    return await service.create(schema)


@router.get(
    '/',
    summary='Gets User list. Available only for managers and admins',
    status_code=status.HTTP_200_OK,
    response_model=list[UserInfo],
    response_model_exclude_none=True,
    responses=error_responses({
        status.HTTP_401_UNAUTHORIZED: 'Authentication required.',
        status.HTTP_403_FORBIDDEN: 'Access or requested change is forbidden.',
    }),
)
async def get_user_list(service: UserServiceDep, current_user: CurrentStaffUser) -> list[User]:
    """Show User list."""
    return await service.get_list(current_user)


@router.get(
    '/me/',
    summary='Get current user info',
    status_code=status.HTTP_200_OK,
    response_model=UserInfo,
    response_model_exclude_none=True,
    responses=error_responses({
        status.HTTP_401_UNAUTHORIZED: 'Authentication required.',
    }),
)
async def get_current_user_info(current_user: CurrentUser) -> User:
    """Get user himself information."""
    logger.info('User gets himself information')
    return current_user


@router.patch(
    '/me/',
    summary='Update current user info',
    description='Update your own profile. Changes to `role` or `is_active` are forbidden.',
    status_code=status.HTTP_200_OK,
    response_model=UserInfo,
    response_model_exclude_none=True,
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing the request body, or duplicate email, phone, or tg_id.',
        status.HTTP_401_UNAUTHORIZED: 'Authentication required.',
        status.HTTP_403_FORBIDDEN: 'Changes to your own role or activity status are forbidden.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid request data.',
    }),
)
async def update_current_user_info(
    service: UserServiceDep, current_user: CurrentUser, update_schema: UserUpdate
) -> User:
    """Update user himself information."""
    return await service.update(current_user=current_user, obj_in=update_schema)


@router.get(
    '/{user_id}/',
    summary='Get User by his id. Available only for managers and admins',
    status_code=status.HTTP_200_OK,
    response_model=UserInfo,
    response_model_exclude_none=True,
    responses=error_responses({
        status.HTTP_401_UNAUTHORIZED: 'Authentication required.',
        status.HTTP_403_FORBIDDEN: 'Access or requested change is forbidden.',
        status.HTTP_404_NOT_FOUND: 'User not found.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid request data.',
    }),
)
async def get_user_info(service: UserServiceDep, current_user: CurrentStaffUser, user_id: int) -> User:
    """Show user information."""
    return await service.get_by_id(user_id=user_id, current_user=current_user)


@router.patch(
    '/{user_id}/',
    summary='Partially update a user by ID',
    description=(
        'A `MANAGER` can update a `USER` except for the role field. '
        'An `ADMIN` can update a `USER` or `MANAGER`, including their role.\n\n '
        'Deactivation returns `409` if there are active bookings. '
        'Otherwise, future bookings with status `BOOKING` are automatically canceled.'
    ),
    status_code=status.HTTP_200_OK,
    response_model=UserInfo,
    response_model_exclude_none=True,
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing the request body, or duplicate email, phone, or tg_id.',
        status.HTTP_401_UNAUTHORIZED: 'Authentication required.',
        status.HTTP_403_FORBIDDEN: 'The requester cannot update the target user or the requested role field.',
        status.HTTP_404_NOT_FOUND: 'User not found.',
        status.HTTP_409_CONFLICT: 'The user has bookings with status ACTIVE that prevent deactivation.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid user ID or update data.',
    }),
)
async def update_user_info(
    service: UserServiceDep, current_user: CurrentStaffUser, user_id: int, update_schema: UserUpdate
) -> User:
    """Update User information with entered Schema."""
    updating_user = await service.get_by_id(user_id=user_id, current_user=current_user)
    return await service.update(db_obj=updating_user, obj_in=update_schema, current_user=current_user)
