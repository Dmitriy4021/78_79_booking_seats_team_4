"""FastAPI service dependencies."""

from typing import Annotated

from fastapi import Depends

from dependencies.db import SessionDep
from services.booking.service import BookingService
from services.cafe import CafeService
from services.media.service import MediaService
from services.table import TableService
from services.time_slot import TimeSlotService
from services.user import UserService


def get_booking_service(session: SessionDep) -> BookingService:
    """Provide the booking service."""
    return BookingService(session)


def get_cafe_service(session: SessionDep) -> CafeService:
    """Provide the cafe service."""
    return CafeService(session)


def get_media_service(session: SessionDep) -> MediaService:
    """Provide the media service."""
    return MediaService(session)


def get_table_service(session: SessionDep) -> TableService:
    """Provide the table service."""
    return TableService(session)


def get_time_slot_service(session: SessionDep) -> TimeSlotService:
    """Provide the time slot service."""
    return TimeSlotService(session)


def get_user_service(session: SessionDep) -> UserService:
    """Provide the user service."""
    return UserService(session)


BookingServiceDep = Annotated[BookingService, Depends(get_booking_service)]
CafeServiceDep = Annotated[CafeService, Depends(get_cafe_service)]
MediaServiceDep = Annotated[MediaService, Depends(get_media_service)]
TableServiceDep = Annotated[TableService, Depends(get_table_service)]
TimeSlotServiceDep = Annotated[TimeSlotService, Depends(get_time_slot_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
