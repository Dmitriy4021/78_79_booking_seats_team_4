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
    summary='List visible time slots in a cafe',
    description=(
        '- `USER` sees only active time slots in an active cafe regardless of `show_active`.\n'
        '- `MANAGER` can list slots in assigned cafes, active slots by default.\n'
        '- `ADMIN` sees all slots in any cafe by default.\n\n'
        'Managers and administrators can list slots in inactive cafes and use `show_active` '
        'to select active (`true`) or inactive (`false`) slots.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: 'The manager is not assigned to this cafe.',
        status.HTTP_404_NOT_FOUND: 'Cafe not found or unavailable to the current user.',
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
    summary='Create a 60-minute slot in an active cafe',
    description=(
        'Only `ADMIN` or a `MANAGER` assigned to the cafe can create a slot in it.\n\n'
        'The cafe must be active. The slot must last exactly 60 minutes without crossing midnight.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing request body.',
        status.HTTP_403_FORBIDDEN: (
            'Only administrators or managers assigned to this cafe can create a time slot in it.'
        ),
        status.HTTP_404_NOT_FOUND: 'Cafe not found or inactive.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: (
            'Invalid cafe ID or time slot data. The interval must last one hour and stay within one day.'
        ),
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
    summary='Get a time slot by ID within a cafe',
    description=(
        'The slot must belong to the cafe in the path.\n\n'
        '- `USER` can read only active slots in active cafes.\n'
        '- `MANAGER` can read active and inactive slots in assigned cafes, '
        'even when the cafe is inactive.\n'
        '- `ADMIN` can read active or inactive slots in any cafe.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: 'The manager is not assigned to this cafe.',
        status.HTTP_404_NOT_FOUND: 'Cafe or time slot not found or unavailable to the current user.',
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
    summary='Partially update a time slot in a cafe',
    description=(
        'Only `ADMIN` or a `MANAGER` assigned to the cafe can update a slot belonging to that cafe. '
        'The cafe and slot may be active or inactive.\n\n'
        'Omitted fields, including time boundaries, keep their values. '
        'The resulting interval must last exactly 60 minutes without crossing midnight, '
        'even if only non-time fields are changed.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing request body.',
        status.HTTP_403_FORBIDDEN: (
            'Only administrators or managers assigned to this cafe can update a time slot in it.'
        ),
        status.HTTP_404_NOT_FOUND: 'Time slot not found in the requested cafe.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: (
            'Invalid cafe ID, time slot ID, or update data. '
            'The resulting interval must last one hour and stay within one day.'
        ),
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
