from fastapi import APIRouter, status

from api.responses import AUTHENTICATED_ROUTER_RESPONSES, error_responses
from dependencies.services import CafeServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from models.cafe import Cafe
from schemas.cafe import CafeCreate, CafeInfo, CafeUpdate

router = APIRouter(responses=AUTHENTICATED_ROUTER_RESPONSES)


@router.get(
    '/',
    response_model=list[CafeInfo],
    summary='List visible cafes',
    description=(
        '- `USER` sees all active cafes regardless of `show_active`.\n'
        '- `MANAGER` sees only assigned cafes, active by default.\n'
        '- `ADMIN` sees all cafes by default.\n\n'
        'Managers and administrators can set `show_active=true` for active cafes '
        'or `false` for inactive cafes.'
    ),
    responses=error_responses({
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid `show_active` query parameter.',
    }),
)
async def get_all_cafes(
    service: CafeServiceDep,
    current_user: CurrentUser,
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
        'A manager can create a cafe regardless of existing assignments and is assigned only '
        'if listed in `managers_id`. Assigned managers must be active users with the `MANAGER` role.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing request body.',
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
) -> Cafe:
    """Create a cafe."""
    return await service.create_cafe(
        cafe_in=cafe_in,
        current_user=current_user,
    )


@router.get(
    '/{cafe_id}',
    response_model=CafeInfo,
    summary='Get a cafe by ID',
    description=(
        '- `USER` can read any active cafe.\n'
        '- `MANAGER` can read assigned cafes, including inactive cafes.\n'
        '- `ADMIN` can read any cafe, including inactive cafes.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: 'The manager is not assigned to this cafe.',
        status.HTTP_404_NOT_FOUND: 'Cafe not found or unavailable to the current user.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID.',
    }),
)
async def get_cafe_by_id(
    cafe_id: int,
    service: CafeServiceDep,
    current_user: CurrentUser,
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
        'Omitted fields keep their values. Set `is_active` to activate or deactivate the cafe.\n\n'
        'If supplied, `managers_id` replaces the assignments. An empty list clears them. '
        'Assigned managers must be active users with the `MANAGER` role.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing request body.',
        status.HTTP_403_FORBIDDEN: 'Only administrators or managers assigned to this cafe can update it.',
        status.HTTP_404_NOT_FOUND: 'Cafe not found.',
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
) -> Cafe:
    """Update a cafe."""
    return await service.update_cafe(
        cafe_id=cafe_id,
        cafe_in=cafe_in,
        current_user=current_user,
    )
