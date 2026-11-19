from fastapi import APIRouter, status
from loguru import logger

from dependencies.services import UserServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from schemas.error import CustomError
from schemas.user import UserCreate, UserInfo, UserUpdate

router = APIRouter()


@router.post(
    '/',
    summary='Registration endpoint',
    status_code=status.HTTP_201_CREATED,
    response_model=UserInfo,
    responses={
        status.HTTP_400_BAD_REQUEST: {
            'model': CustomError,
            'description': ('400: Bad Request - Error in request parameters'),
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            'model': CustomError,
            'description': ('422: Unprocessable Content - Validation error'),
        },
    },
)
async def register_user(service: UserServiceDep, schema: UserCreate) -> UserInfo:
    """Register new user."""
    return await service.create(schema)


@router.get(
    '/',
    summary='Gets User list. Available only for managers and admins',
    status_code=status.HTTP_200_OK,
    response_model=list[UserInfo],
    response_model_exclude_none=True,
    responses={
        status.HTTP_400_BAD_REQUEST: {
            'model': CustomError,
            'description': ('400: Bad Request - Error in request parameters'),
        },
        status.HTTP_401_UNAUTHORIZED: {
            'model': CustomError,
            'description': ('401: Unauthorized - Unauthorized user'),
        },
        status.HTTP_403_FORBIDDEN: {
            'model': CustomError,
            'description': ('403: Forbidden - User dont have access'),
        },
    },
)
async def get_user_list(service: UserServiceDep, current_user: CurrentStaffUser) -> list[UserInfo]:
    """Show User list."""
    return await service.get_list(current_user)


@router.get(
    '/me/',
    summary='Get current user info',
    status_code=status.HTTP_200_OK,
    response_model=UserInfo,
    response_model_exclude_none=True,
    responses={
        status.HTTP_400_BAD_REQUEST: {
            'model': CustomError,
            'description': ('400: Bad Request - Error in request parameters'),
        },
        status.HTTP_401_UNAUTHORIZED: {
            'model': CustomError,
            'description': ('401: Unauthorized - Unauthorized user'),
        },
    },
)
async def get_current_user_info(current_user: CurrentUser) -> UserInfo:
    """Get user himself information."""
    logger.info('User gets himself information')
    return current_user


@router.patch(
    '/me/',
    summary='Update current user info',
    status_code=status.HTTP_200_OK,
    response_model=UserInfo,
    response_model_exclude_none=True,
    responses={
        status.HTTP_400_BAD_REQUEST: {
            'model': CustomError,
            'description': ('400: Bad Request - Error in request parameters'),
        },
        status.HTTP_401_UNAUTHORIZED: {
            'model': CustomError,
            'description': ('401: Unauthorized - Unauthorized user'),
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            'model': CustomError,
            'description': ('422: Unprocessable Content - Validation error'),
        },
    },
)
async def update_current_user_info(
    service: UserServiceDep, current_user: CurrentUser, update_schema: UserUpdate
) -> UserInfo:
    """Update user himself information."""
    return await service.update(current_user=current_user, obj_in=update_schema)


@router.get(
    '/{user_id}/',
    summary='Get User by his id. Available only for managers and admins',
    status_code=status.HTTP_200_OK,
    response_model=UserInfo,
    response_model_exclude_none=True,
    responses={
        status.HTTP_400_BAD_REQUEST: {
            'model': CustomError,
            'description': ('400: Bad Request - Error in request parameters'),
        },
        status.HTTP_401_UNAUTHORIZED: {
            'model': CustomError,
            'description': ('401: Unauthorized - Unauthorized user'),
        },
        status.HTTP_403_FORBIDDEN: {
            'model': CustomError,
            'description': ('403: Forbidden - User dont have access'),
        },
        status.HTTP_404_NOT_FOUND: {'model': CustomError, 'description': ('404: Not Found - Not Found')},
    },
)
async def get_user_info(service: UserServiceDep, current_user: CurrentStaffUser, user_id: int) -> UserInfo:
    """Show user information."""
    return await service.get_by_id(user_id=user_id, current_user=current_user)


@router.patch(
    '/{user_id}/',
    summary='Update User information by his id. Available only for managers and admins',
    status_code=status.HTTP_200_OK,
    response_model=UserInfo,
    response_model_exclude_none=True,
    responses={
        status.HTTP_400_BAD_REQUEST: {
            'model': CustomError,
            'description': ('400: Bad Request - Error in request parameters'),
        },
        status.HTTP_401_UNAUTHORIZED: {
            'model': CustomError,
            'description': ('401: Unauthorized - Unauthorized user'),
        },
        status.HTTP_403_FORBIDDEN: {
            'model': CustomError,
            'description': ('403: Forbidden - User dont have access'),
        },
        status.HTTP_404_NOT_FOUND: {'model': CustomError, 'description': ('404: Not Found - Not Found')},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            'model': CustomError,
            'description': ('422: Unprocessable Content - Validation error'),
        },
    },
)
async def update_user_info(
    service: UserServiceDep, current_user: CurrentStaffUser, user_id: int, update_schema: UserUpdate
) -> UserInfo:
    """Update User information with entered Schema."""
    updating_user = await service.get_by_id(user_id=user_id, current_user=current_user)
    return await service.update(db_obj=updating_user, obj_in=update_schema, current_user=current_user)
