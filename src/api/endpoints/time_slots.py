from fastapi import APIRouter, status

from api.responses import AUTHENTICATED_ROUTER_RESPONSES, error_responses
from dependencies.services import TimeSlotServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from models.time_slot import TimeSlot
from schemas.time_slot import TimeSlotCreate, TimeSlotInfo, TimeSlotUpdate

router = APIRouter(responses=AUTHENTICATED_ROUTER_RESPONSES)


@router.get(
    '/',
    response_model=list[TimeSlotInfo],
    summary='List time slots',
    description=(
        '- `USER` sees active slots in active cafes regardless of `show_active`.\n'
        '- `MANAGER` sees active slots by default. Inactive cafes and `show_active=false` require '
        'an assignment to the cafe.\n'
        '- `ADMIN` sees all slots by default and can filter by `show_active`.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: 'An inactive cafe or slot list requires a manager assignment.',
        status.HTTP_404_NOT_FOUND: 'Cafe not found or inactive for `USER`.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID or `show_active` query parameter.',
    }),
)
async def get_time_slots(
    cafe_id: int,
    service: TimeSlotServiceDep,
    current_user: CurrentUser,
    show_active: bool | None = None,
) -> list[TimeSlot]:
    """Get all time slots of a cafe."""
    return await service.get_time_slots_by_cafe(
        cafe_id=cafe_id,
        current_user=current_user,
        show_active=show_active,
    )


@router.post(
    '/',
    response_model=TimeSlotInfo,
    status_code=status.HTTP_201_CREATED,
    summary='Create a time slot',
    description=(
        '`ADMIN` and assigned `MANAGER` can create slots in active or inactive cafes. '
        'A slot must last exactly 60 minutes and stay within one day.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Bad request.',
        status.HTTP_403_FORBIDDEN: 'Time slot creation forbidden.',
        status.HTTP_404_NOT_FOUND: 'Cafe not found.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID or time slot data.',
    }),
)
async def create_time_slot(
    cafe_id: int,
    time_slot_in: TimeSlotCreate,
    service: TimeSlotServiceDep,
    current_user: CurrentStaffUser,
) -> TimeSlot:
    """Create a time slot in a cafe."""
    return await service.create_time_slot(
        cafe_id=cafe_id,
        time_slot_in=time_slot_in,
        current_user=current_user,
    )


@router.get(
    '/{time_slot_id}',
    response_model=TimeSlotInfo,
    summary='Get a time slot by ID',
    description=(
        'The slot must belong to the specified cafe. If either the cafe or slot is inactive, '
        'only `ADMIN` and assigned `MANAGER` can read it.'
    ),
    responses=error_responses({
        status.HTTP_404_NOT_FOUND: 'The slot is missing or inaccessible in this cafe.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID or time slot ID.',
    }),
)
async def get_time_slot(
    cafe_id: int,
    time_slot_id: int,
    service: TimeSlotServiceDep,
    current_user: CurrentUser,
) -> TimeSlot:
    """Get a time slot by ID within a cafe."""
    return await service.get_time_slot_by_id(
        cafe_id=cafe_id,
        time_slot_id=time_slot_id,
        current_user=current_user,
    )


@router.patch(
    '/{time_slot_id}',
    response_model=TimeSlotInfo,
    summary='Update a time slot',
    description=(
        '`ADMIN` and assigned `MANAGER` can edit slots in active or inactive cafes. '
        'The interval must stay within one day and last 60 minutes. '
        'Active `BOOKING` or `ACTIVE` bookings dated today or later block changes to the time.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Bad request.',
        status.HTTP_403_FORBIDDEN: 'Time slot update forbidden.',
        status.HTTP_404_NOT_FOUND: 'Time slot not found in the requested cafe.',
        status.HTTP_409_CONFLICT: 'Existing bookings block a time change.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID, time slot ID or update data.',
    }),
)
async def update_time_slot(
    cafe_id: int,
    time_slot_id: int,
    time_slot_in: TimeSlotUpdate,
    service: TimeSlotServiceDep,
    current_user: CurrentStaffUser,
) -> TimeSlot:
    """Update a time slot within a cafe."""
    return await service.update_time_slot(
        cafe_id=cafe_id,
        time_slot_id=time_slot_id,
        time_slot_in=time_slot_in,
        current_user=current_user,
    )
