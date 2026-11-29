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
    summary='List visible cafes',
    description=(
        '- `USER` sees all active cafes regardless of `show_active`.\n'
        '- `MANAGER` sees all active cafes when `show_active` is omitted or `true`. '
        'With `show_active=false`, the list contains only inactive cafes assigned to that manager.\n'
        '- `ADMIN` sees all cafes by default. Set `show_active=true` for active cafes '
        'or `show_active=false` for inactive cafes.'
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
    summary='Create a cafe and assign managers',
    description=(
        'Only `ADMIN` and `MANAGER` can create a cafe.\n\n'
        'A manager can create a cafe regardless of existing assignments. The creator is '
        'automatically added to the supplied `managers_id` list if absent. '
        'Assigned managers must be active users with the `MANAGER` role.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Request body parsing failed or the referenced image is unavailable.',
        status.HTTP_403_FORBIDDEN: 'Only administrators and managers can create a cafe.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: (
            'Invalid request data, or a manager ID does not belong to an active user with the manager role.'
        ),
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
        '- `USER` can read any active cafe.\n'
        '- `MANAGER` can read any active cafe. Access to an inactive cafe requires an assignment.\n'
        '- `ADMIN` can read any cafe, including inactive cafes.'
    ),
    responses=error_responses({
        status.HTTP_404_NOT_FOUND: (
            'Cafe does not exist, or a USER or MANAGER requested an inactive cafe '
            'without the required access.'
        ),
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
    summary='Partially update a cafe',
    description=(
        'Only `ADMIN` or a `MANAGER` assigned to this cafe can update it, even when the cafe is inactive.\n\n'
        'Omitted fields keep their values. Only an `ADMIN` can change `is_active`.\n\n'
        'Deactivation returns `409` if there are active bookings. '
        'Otherwise, future bookings with status `BOOKING` are automatically canceled.\n\n'
        'If supplied, `managers_id` replaces the assignments. An empty list clears them. '
        'Assigned managers must be active users with the `MANAGER` role.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Request body parsing failed or the referenced image is unavailable.',
        status.HTTP_403_FORBIDDEN: (
            'The requester lacks update access to the cafe, or a manager tried to change its activity status.'
        ),
        status.HTTP_404_NOT_FOUND: 'Cafe not found.',
        status.HTTP_409_CONFLICT: 'The cafe has bookings with status ACTIVE and is_active=true.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: (
            'Invalid cafe ID or update data. Manager IDs must identify active users with the manager role.'
        ),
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
