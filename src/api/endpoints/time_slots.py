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
        '- `MANAGER` can view active and inactive slots in assigned cafes, whether the cafe is active '
        'or inactive. In other active cafes, only active slots are accessible. '
        'Slots in other inactive cafes are inaccessible. '
        'The list returns active slots by default or with `show_active=true`. '
        'Use `show_active=false` to list inactive slots in an assigned cafe.\n'
        '- `ADMIN` sees all slots in any cafe by default. Set `show_active=true` for active slots '
        'or `show_active=false` for inactive slots.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: (
            'A manager requested an inactive cafe or inactive time slots outside their assignments.'
        ),
        status.HTTP_404_NOT_FOUND: 'Cafe does not exist, or a USER requested an inactive cafe.',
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
        '- `MANAGER` can view active and inactive slots in assigned cafes, whether the cafe is active '
        'or inactive. In other active cafes, only active slots are accessible. '
        'Slots in other inactive cafes are inaccessible.\n'
        '- `ADMIN` can read active or inactive slots in any cafe.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: (
            'A manager requested an inactive cafe or an inactive time slot outside their assignments.'
        ),
        status.HTTP_404_NOT_FOUND: (
            'Cafe or time slot not found, time slot belongs to another cafe, '
            'or a USER requested an inactive cafe or time slot.'
        ),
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
        'The resulting interval must last exactly 60 minutes without crossing midnight. '
        'The time cannot be changed while the slot is used by active bookings with status BOOKING or ACTIVE.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing request body.',
        status.HTTP_403_FORBIDDEN: (
            'Only administrators or managers assigned to this cafe can update a time slot in it.'
        ),
        status.HTTP_404_NOT_FOUND: 'Time slot not found in the requested cafe.',
        status.HTTP_409_CONFLICT: 'This time slot is used by bookings that prevent a time change.',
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
