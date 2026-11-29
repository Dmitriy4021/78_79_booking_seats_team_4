from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.enums import UserRole
from crud.booking import booking_crud
from crud.cafe import cafe_crud
from crud.time_slot import time_slot_crud
from exceptions import ConflictError, NotFoundError, UnprocessableError
from models.time_slot import TimeSlot
from models.user import User
from schemas.time_slot import TimeSlotCreate, TimeSlotUpdate
from schemas.validators import validate_time_slot_interval
from services.booking.validators import BOOKING_CONFLICT_STATUSES
from services.filters import get_active_filter
from services.permissions import check_cafe_manager
from services.validators import get_object_or_error

TIME_SLOT_HAS_ACTIVE_BOOKINGS_ERROR = 'Cannot change the time of a slot with active or pending bookings.'
TIME_SLOT_CREATED_LOG_MESSAGE = 'Time slot created: id={}'
TIME_SLOT_CREATE_FAILED_LOG_MESSAGE = 'Database error while creating a time slot.'
TIME_SLOT_UPDATED_LOG_MESSAGE = 'Time slot updated: id={}'
TIME_SLOT_UPDATE_FAILED_LOG_MESSAGE = 'Database error while updating a time slot.'
TIME_SLOT_DUPLICATE_ERROR = 'An active time slot with this start time already exists in this cafe.'


class TimeSlotService:
    """Business logic for time slots."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._crud = time_slot_crud
        self._cafe_crud = cafe_crud
        self._booking_crud = booking_crud

    async def get_time_slots_by_cafe(
        self,
        cafe_id: int,
        current_user: User,
        show_active: bool | None = None,
    ) -> list[TimeSlot]:
        """Get all time slots of a cafe."""
        cafe_is_active = True if current_user.role == UserRole.USER else None
        cafe = await get_object_or_error(
            session=self._session,
            crud=self._cafe_crud,
            obj_id=cafe_id,
            is_active=cafe_is_active,
        )
        if current_user.role == UserRole.MANAGER and (show_active is False or not cafe.is_active):
            await check_cafe_manager(cafe_id, current_user, self._session)

        time_slot_is_active = get_active_filter(
            role=current_user.role,
            show_active=show_active,
        )

        return await self._crud.get_by_cafe(
            cafe_id=cafe_id,
            session=self._session,
            is_active=time_slot_is_active,
        )

    async def get_time_slot_by_id(
        self,
        cafe_id: int,
        time_slot_id: int,
        current_user: User,
    ) -> TimeSlot:
        """Get a time slot by ID within a cafe."""
        cafe_is_active = True if current_user.role == UserRole.USER else None
        cafe = await get_object_or_error(
            session=self._session,
            crud=self._cafe_crud,
            obj_id=cafe_id,
            is_active=cafe_is_active,
        )

        time_slot = await self._crud.get_by_id_and_cafe(
            obj_id=time_slot_id,
            cafe_id=cafe_id,
            session=self._session,
            is_active=True if current_user.role == UserRole.USER else None,
        )

        if time_slot is None:
            raise NotFoundError(f'Time slot with ID {time_slot_id} not found.')

        if current_user.role == UserRole.MANAGER and (not cafe.is_active or not time_slot.is_active):
            if not await self._cafe_crud.is_cafe_manager(cafe_id, current_user.id, self._session):
                raise NotFoundError(f'Time slot with ID {time_slot_id} not found.')

        return time_slot

    async def create_time_slot(
        self,
        cafe_id: int,
        time_slot_in: TimeSlotCreate,
        current_user: User,
    ) -> TimeSlot:
        """Create a time slot for a cafe."""
        await check_cafe_manager(cafe_id, current_user, self._session)

        cafe = await get_object_or_error(
            session=self._session,
            crud=self._cafe_crud,
            obj_id=cafe_id,
            is_active=None,
        )

        if await self._crud.get_duplicate(
            cafe_id=cafe_id,
            start_time=time_slot_in.start_time,
            session=self._session,
        ):
            raise ConflictError(TIME_SLOT_DUPLICATE_ERROR)

        try:
            time_slot = await self._crud.create_for_cafe(
                cafe=cafe,
                obj_in=time_slot_in,
                session=self._session,
            )
            await self._session.commit()
        except SQLAlchemyError:
            await self._session.rollback()
            logger.exception(TIME_SLOT_CREATE_FAILED_LOG_MESSAGE)
            raise
        except Exception:
            await self._session.rollback()
            raise

        logger.info(TIME_SLOT_CREATED_LOG_MESSAGE, time_slot.id)

        return time_slot

    async def update_time_slot(
        self,
        cafe_id: int,
        time_slot_id: int,
        time_slot_in: TimeSlotUpdate,
        current_user: User,
    ) -> TimeSlot:
        """Update a time slot within a cafe."""
        await check_cafe_manager(cafe_id, current_user, self._session)

        time_slot = await self._crud.get_by_id_and_cafe(
            obj_id=time_slot_id,
            cafe_id=cafe_id,
            session=self._session,
            is_active=None,
        )
        if time_slot is None:
            raise NotFoundError('Time slot not found.')

        update_data = time_slot_in.model_dump(exclude_unset=True)
        start_time = update_data.get('start_time', time_slot.start_time)
        end_time = update_data.get('end_time', time_slot.end_time)

        is_active = update_data.get('is_active', time_slot.is_active)
        if is_active:
            if await self._crud.get_duplicate(
                cafe_id=cafe_id,
                start_time=start_time,
                session=self._session,
                exclude_id=time_slot_id,
            ):
                raise ConflictError(TIME_SLOT_DUPLICATE_ERROR)

        try:
            validate_time_slot_interval(start_time, end_time)
        except ValueError as exc:
            raise UnprocessableError(str(exc)) from exc

        try:
            if (start_time, end_time) != (time_slot.start_time, time_slot.end_time):
                if await self._booking_crud.has_bookings_for_slot(
                    time_slot_id, BOOKING_CONFLICT_STATUSES, self._session
                ):
                    raise ConflictError(TIME_SLOT_HAS_ACTIVE_BOOKINGS_ERROR)

            await self._crud.update(time_slot, time_slot_in, self._session)
            await self._session.commit()
        except SQLAlchemyError:
            await self._session.rollback()
            logger.exception(TIME_SLOT_UPDATE_FAILED_LOG_MESSAGE)
            raise
        except Exception:
            await self._session.rollback()
            raise

        logger.info(TIME_SLOT_UPDATED_LOG_MESSAGE, time_slot.id)

        return time_slot
