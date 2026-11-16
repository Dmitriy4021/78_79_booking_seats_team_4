from fastapi import APIRouter, status

from dependencies.services import BookingServiceDep
from dependencies.user import CurrentUser
from schemas.booking import BookingCreate, BookingInfo, BookingUpdate
from schemas.error import CustomError

BOOKING_ERROR_RESPONSES = {
    status.HTTP_400_BAD_REQUEST: {
        'model': CustomError,
        'description': 'Invalid booking parameters or operation.',
    },
    status.HTTP_403_FORBIDDEN: {
        'model': CustomError,
        'description': 'Access to the booking or the requested change is forbidden.',
    },
    status.HTTP_404_NOT_FOUND: {
        'model': CustomError,
        'description': 'Booking not found.',
    },
}

router = APIRouter(
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            'model': CustomError,
            'description': 'Authentication required.',
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            'model': CustomError,
            'description': 'Invalid request data or booking time.',
        },
    },
)


@router.post(
    path='',
    response_model=BookingInfo,
    status_code=status.HTTP_201_CREATED,
    summary='Create a booking',
    description=(
        'Create a BOOKING record for the authenticated user. '
        'Validate resource availability, cafe membership, start time '
        'and conflicts with existing user and table bookings.'
    ),
    responses={
        status.HTTP_400_BAD_REQUEST: BOOKING_ERROR_RESPONSES[status.HTTP_400_BAD_REQUEST],
    },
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
    summary='Get bookings',
    description=(
        'Clients see their own active records and can filter only by cafe_id. '
        'Managers see assigned cafes (active records by default); administrators see all records. '
        'Staff can filter by cafe_id, user_id and show_active '
        '(true: active, false: inactive; refers to is_active, not status).'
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
        'Return booking details, including inactive records. '
        'Clients can access only their own bookings; administrators can access any booking. '
        'Managers can access bookings in assigned cafes and their own bookings in other cafes.'
    ),
    responses=BOOKING_ERROR_RESPONSES,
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
        'Update supplied fields; null is rejected and tables_slots replaces the selected pairs. '
        'Clients can edit their own BOOKING records only before the original start '
        'and request only CANCELED as a new status. '
        'Administrators and managers of the booking cafe are exempt from these time and status limits. '
        'Managers editing their own bookings in other cafes follow client restrictions.'
    ),
    responses=BOOKING_ERROR_RESPONSES,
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
