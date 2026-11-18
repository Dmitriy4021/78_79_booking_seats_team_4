"""Dependencies which provide the services (for FastAPI ``Depends``)."""

from typing import Annotated

from fastapi import Depends

from dependencies.db import SessionDep
from services.booking.service import BookingService
from services.media import MediaService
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
