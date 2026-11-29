from fastapi import APIRouter, status

from api.responses import AUTHENTICATED_ROUTER_RESPONSES, error_responses
from dependencies.services import BookingServiceDep
from dependencies.user import CurrentUser
from schemas.booking import BookingCreate, BookingInfo, BookingUpdate

router = APIRouter(responses=AUTHENTICATED_ROUTER_RESPONSES)


@router.post(
    path='',
    response_model=BookingInfo,
    status_code=status.HTTP_201_CREATED,
    summary='Create a booking',
    description=(
        'Creates a `BOOKING` for the caller. Choose active tables and slots in an active cafe, '
        'with enough seats and no overlaps for the caller or selected tables. '
        'The start cannot be in the past.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Invalid booking selection.',
    }),
)
async def create_booking(
    booking_in: BookingCreate,
    current_user: CurrentUser,
    booking_service: BookingServiceDep,
) -> BookingInfo:
    """Create a booking for the authenticated user."""
    return await booking_service.create_booking(
        booking_in=booking_in,
        current_user=current_user,
    )


@router.get(
    path='',
    response_model=list[BookingInfo],
    summary='List bookings',
    description=(
        '- `USER` sees their own active bookings and can filter by `cafe_id`.\n'
        '- `MANAGER` sees assigned cafes, with active bookings by default. `ADMIN` sees all bookings.\n'
        '- Staff can filter by `cafe_id`, `user_id` and `show_active` (the `is_active` flag).'
    ),
)
async def get_bookings(
    current_user: CurrentUser,
    booking_service: BookingServiceDep,
    cafe_id: int | None = None,
    user_id: int | None = None,
    show_active: bool | None = None,
) -> list[BookingInfo]:
    """Get bookings visible to the authenticated user."""
    return await booking_service.get_bookings(
        current_user=current_user,
        cafe_id=cafe_id,
        user_id=user_id,
        show_active=show_active,
    )


@router.get(
    path='/{booking_id}',
    response_model=BookingInfo,
    summary='Get a booking by ID',
    description=(
        'Includes inactive records. `USER` can read their own bookings. '
        '`MANAGER` can also read bookings in assigned cafes. `ADMIN` can read any booking.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Bad request.',
        status.HTTP_403_FORBIDDEN: 'Access to the booking is forbidden.',
        status.HTTP_404_NOT_FOUND: 'Booking not found.',
    }),
)
async def get_booking(
    booking_id: int,
    current_user: CurrentUser,
    booking_service: BookingServiceDep,
) -> BookingInfo:
    """Get a booking by ID."""
    return await booking_service.get_booking(
        booking_id=booking_id,
        current_user=current_user,
    )


@router.patch(
    path='/{booking_id}',
    response_model=BookingInfo,
    summary='Update or cancel a booking',
    description=(
        'Owners without staff access can edit `BOOKING` records before the original start '
        'and may only set the status to `CANCELED`. '
        '`ADMIN` and assigned `MANAGER` can edit bookings in any status, including after the start. '
        'A new start cannot be in the past. `tables_slots` replaces all selected pairs. '
        'Explicit `null` values are rejected.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Invalid booking parameters or operation.',
        status.HTTP_403_FORBIDDEN: 'Access to the booking or the requested change is forbidden.',
        status.HTTP_404_NOT_FOUND: 'Booking not found.',
    }),
)
async def update_booking(
    booking_id: int,
    booking_in: BookingUpdate,
    current_user: CurrentUser,
    booking_service: BookingServiceDep,
) -> BookingInfo:
    """Update or cancel a booking after checking access and restrictions."""
    return await booking_service.update_booking(
        booking_id=booking_id,
        booking_in=booking_in,
        current_user=current_user,
    )
