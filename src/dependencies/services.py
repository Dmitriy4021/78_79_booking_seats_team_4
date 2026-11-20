"""Dependencies which provide the services (for FastAPI ``Depends``)."""

from typing import Annotated

from fastapi import Depends

from dependencies.db import SessionDep
from services.booking.service import BookingService
from services.cafe import CafeService
from services.media.service import MediaService
from services.table import TableService
from services.time_slot import TimeSlotService
from services.user import UserService


def get_media_service(session: SessionDep) -> MediaService:
    """Provide the media service.

    Parameters
    ----------
    session
        The database session of the current request (injected by FastAPI).

    Returns
    -------
    MediaService
        A new service working on this request's session.
    """
    return MediaService(session)


MediaServiceDep = Annotated[MediaService, Depends(get_media_service)]


def get_user_service(session: SessionDep) -> UserService:
    """Provide service to work with users, including validations and inner manipulations."""
    return UserService(session)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]


def get_booking_service(session: SessionDep) -> BookingService:
    """Provide the booking service using the current request's session."""
    return BookingService(session)


BookingServiceDep = Annotated[BookingService, Depends(get_booking_service)]


def get_cafe_service(session: SessionDep) -> CafeService:
    """Provide the cafe service using the current request's session."""
    return CafeService(session)


CafeServiceDep = Annotated[CafeService, Depends(get_cafe_service)]


def get_table_service(session: SessionDep) -> TableService:
    """Provide the table service using the current request's session."""
    return TableService(session)


TableServiceDep = Annotated[TableService, Depends(get_table_service)]


def get_time_slot_service(session: SessionDep) -> TimeSlotService:
    """Provide the time slot service using the current request's session."""
    return TimeSlotService(session)


TimeSlotServiceDep = Annotated[TimeSlotService, Depends(get_time_slot_service)]
