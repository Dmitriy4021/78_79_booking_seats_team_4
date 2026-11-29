from fastapi import APIRouter, status

from api.responses import AUTHENTICATED_ROUTER_RESPONSES, error_responses
from dependencies.redis import RedisDep
from dependencies.services import CafeServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from models.cafe import Cafe
from schemas.cafe import CafeCreate, CafeInfo, CafeUpdate
from utils.cache import cache_decorator, clear_cafe_cache

router = APIRouter(responses=AUTHENTICATED_ROUTER_RESPONSES)


@router.get(
    '/',
    response_model=list[CafeInfo],
    summary='List cafes',
    description=(
        '- `USER` sees active cafes regardless of `show_active`.\n'
        '- `MANAGER` sees active cafes by default or with `show_active=true`. '
        '`show_active=false` lists assigned inactive cafes.\n'
        '- `ADMIN` sees all cafes by default and can filter by `show_active`.'
    ),
    responses=error_responses({
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid `show_active` query parameter.',
    }),
)
@cache_decorator(response_model=list[CafeInfo])
async def get_all_cafes(
    service: CafeServiceDep,
    current_user: CurrentUser,
    redis: RedisDep,
    show_active: bool | None = None,
) -> list[Cafe]:
    """Get a list of cafes."""
    return await service.get_all_cafes(
        current_user=current_user,
        show_active=show_active,
    )


@router.post(
    '/',
    response_model=CafeInfo,
    status_code=status.HTTP_201_CREATED,
    response_model_exclude_none=True,
    summary='Create a cafe',
    description=(
        '`ADMIN` and `MANAGER` can create cafes. A manager who creates a cafe is assigned automatically. '
        '`managers_id` must identify active managers.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'The referenced image is unavailable.',
        status.HTTP_403_FORBIDDEN: 'Only administrators and managers can create a cafe.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: ('Invalid cafe data or manager IDs.'),
    }),
)
async def create_new_cafe(
    cafe_in: CafeCreate,
    service: CafeServiceDep,
    current_user: CurrentStaffUser,
    redis: RedisDep,
) -> Cafe:
    """Create a cafe."""
    new_cafe = await service.create_cafe(
        cafe_in=cafe_in,
        current_user=current_user,
    )
    await clear_cafe_cache(redis)

    return new_cafe


@router.get(
    '/{cafe_id}',
    response_model=CafeInfo,
    summary='Get a cafe by ID',
    description=(
        'Any signed-in user can read an active cafe. Inactive cafes are visible to `ADMIN` '
        'and assigned `MANAGER` users.'
    ),
    responses=error_responses({
        status.HTTP_404_NOT_FOUND: 'Cafe not found or inaccessible.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID.',
    }),
)
@cache_decorator(response_model=CafeInfo)
async def get_cafe_by_id(
    cafe_id: int,
    service: CafeServiceDep,
    current_user: CurrentUser,
    redis: RedisDep,
) -> Cafe:
    """Get a cafe by ID."""
    return await service.get_cafe_by_id(
        cafe_id=cafe_id,
        current_user=current_user,
    )


@router.patch(
    '/{cafe_id}',
    response_model=CafeInfo,
    summary='Update a cafe',
    description=(
        '`ADMIN` and assigned `MANAGER` can edit active or inactive cafes. Only `ADMIN` can change '
        '`is_active`. Active bookings with status `ACTIVE` dated today or later block deactivation. '
        'Otherwise, it cancels future `BOOKING` records. `managers_id` replaces assignments with active '
        'managers. An empty list clears them.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'The referenced image is unavailable.',
        status.HTTP_403_FORBIDDEN: 'Update or activity change forbidden.',
        status.HTTP_404_NOT_FOUND: 'Cafe not found.',
        status.HTTP_409_CONFLICT: 'Active bookings block deactivation.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID, update data or manager IDs.',
    }),
)
async def update_cafe(
    cafe_id: int,
    cafe_in: CafeUpdate,
    service: CafeServiceDep,
    current_user: CurrentStaffUser,
    redis: RedisDep,
) -> Cafe:
    """Update a cafe."""
    updated_cafe = await service.update_cafe(
        cafe_id=cafe_id,
        cafe_in=cafe_in,
        current_user=current_user,
    )

    await clear_cafe_cache(redis)

    return updated_cafe
