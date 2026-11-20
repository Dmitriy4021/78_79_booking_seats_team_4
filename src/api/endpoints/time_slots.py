from fastapi import APIRouter, status

from dependencies.services import TimeSlotServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from schemas.time_slot import TimeSlotCreate, TimeSlotInfo, TimeSlotUpdate

router = APIRouter()


@router.get(
    '/',
    response_model=list[TimeSlotInfo],
    summary='Get cafe time slots',
    description='Get all time slots of a cafe.',
)
async def get_time_slots(
    cafe_id: int,
    service: TimeSlotServiceDep,
    current_user: CurrentUser,
    show_active: bool | None = None,
) -> list[TimeSlotInfo]:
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
    summary='Create a cafe time slot',
    description='Create a new time slot in a cafe.',
)
async def create_time_slot(
    cafe_id: int,
    time_slot_in: TimeSlotCreate,
    service: TimeSlotServiceDep,
    current_user: CurrentStaffUser,
) -> TimeSlotInfo:
    """Create a time slot in a cafe."""
    return await service.create_time_slot(
        cafe_id=cafe_id,
        time_slot_in=time_slot_in,
        current_user=current_user,
    )


@router.get(
    '/{time_slot_id}',
    response_model=TimeSlotInfo,
    summary='Get a cafe time slot',
    description='Get a time slot by ID within a cafe.',
)
async def get_time_slot(
    cafe_id: int,
    time_slot_id: int,
    service: TimeSlotServiceDep,
    current_user: CurrentUser,
) -> TimeSlotInfo:
    """Get a time slot by ID within a cafe."""
    return await service.get_time_slot_by_id(
        cafe_id=cafe_id,
        time_slot_id=time_slot_id,
        current_user=current_user,
    )


@router.patch(
    '/{time_slot_id}',
    response_model=TimeSlotInfo,
    summary='Update a cafe time slot',
    description='Update a time slot within a cafe.',
)
async def update_time_slot(
    cafe_id: int,
    time_slot_id: int,
    time_slot_in: TimeSlotUpdate,
    service: TimeSlotServiceDep,
    current_user: CurrentStaffUser,
) -> TimeSlotInfo:
    """Update a time slot within a cafe."""
    return await service.update_time_slot(
        cafe_id=cafe_id,
        time_slot_id=time_slot_id,
        time_slot_in=time_slot_in,
        current_user=current_user,
    )
