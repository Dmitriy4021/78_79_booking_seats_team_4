from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.enums import BookingNotificationEvent, UserRole
from crud.cafe import cafe_crud
from crud.user import user_crud
from exceptions import ConflictError, ForbiddenError, NotFoundError
from models.cafe import Cafe
from models.user import User
from schemas.cafe import CafeCreate, CafeUpdate
from services.booking.service import BookingService
from services.filters import get_active_filter
from services.media.service import MediaService
from services.notifications.dispatcher import notify_canceled_bookings
from services.permissions import check_cafe_manager
from services.validators import is_deactivation_transition, validate_cafe_managers

CAFE_CREATED_LOG_MESSAGE = 'Cafe created: id={}'
CAFE_CREATE_FAILED_LOG_MESSAGE = 'Database error while creating a cafe.'
CAFE_UPDATED_LOG_MESSAGE = 'Cafe updated: id={}'
CAFE_UPDATE_FAILED_LOG_MESSAGE = 'Database error while updating a cafe.'
CAFE_DUPLICATE_NAME_ERROR = 'A cafe with this name already exists.'


class CafeService:
    """Business logic for cafes."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._crud = cafe_crud
        self._user_crud = user_crud
        self._media_service = MediaService(session)
        self._booking_service = BookingService(session)

    async def get_all_cafes(
        self,
        current_user: User,
        show_active: bool | None = None,
    ) -> list[Cafe]:
        """Get all cafes."""
        if current_user.role == UserRole.MANAGER and show_active is False:
            return await self._crud.get_by_manager(
                manager_id=current_user.id,
                session=self._session,
                is_active=False,
            )

        is_active: bool | None

        if current_user.role == UserRole.MANAGER:
            is_active = True
        else:
            is_active = get_active_filter(
                role=current_user.role,
                show_active=show_active,
            )

        return await self._crud.get_multi(
            self._session,
            is_active=is_active,
        )

    async def create_cafe(
        self,
        cafe_in: CafeCreate,
        current_user: User,
    ) -> Cafe:
        """Create a cafe."""
        try:
            if await self._crud.get_by_name(cafe_in.name, self._session):
                raise ConflictError(CAFE_DUPLICATE_NAME_ERROR)

            manager_ids = list(cafe_in.managers_id or [])

            if current_user.role == UserRole.MANAGER and current_user.id not in manager_ids:
                manager_ids.append(current_user.id)

            managers = await self._user_crud.get_by_ids(
                manager_ids,
                self._session,
            )
            validate_cafe_managers(
                managers,
                manager_ids,
            )
            await self._media_service.ensure_exists(cafe_in.photo_id)
            cafe = await self._crud.create_with_managers(
                cafe_in,
                self._session,
                managers,
            )
            await self._session.commit()
        except SQLAlchemyError:
            await self._session.rollback()
            logger.exception(CAFE_CREATE_FAILED_LOG_MESSAGE)
            raise
        except Exception:
            await self._session.rollback()
            raise

        logger.info(CAFE_CREATED_LOG_MESSAGE, cafe.id)

        return cafe

    async def get_cafe_by_id(
        self,
        cafe_id: int,
        current_user: User,
    ) -> Cafe:
        """Get a cafe by ID."""
        is_active = True if current_user.role == UserRole.USER else None
        cafe = await self._crud.get_with_managers(
            cafe_id=cafe_id,
            session=self._session,
            is_active=is_active,
        )

        if cafe is None:
            raise NotFoundError(f'Cafe with ID {cafe_id} not found.')

        if current_user.role == UserRole.MANAGER and not cafe.is_active:
            if current_user not in cafe.managers:
                raise NotFoundError(f'Cafe with ID {cafe_id} not found.')

        return cafe

    async def update_cafe(
        self,
        cafe_id: int,
        cafe_in: CafeUpdate,
        current_user: User,
    ) -> Cafe:
        """Update a cafe."""
        cafe = await self._crud.get_with_managers(
            cafe_id=cafe_id,
            session=self._session,
            is_active=None,
        )

        if cafe is None:
            raise NotFoundError(f'Cafe with ID {cafe_id} not found.')

        await check_cafe_manager(cafe_id, current_user, self._session)

        if (
            cafe_in.name is not None
            and cafe_in.name != cafe.name
            and await self._crud.get_by_name(
                cafe_in.name,
                self._session,
                exclude_id=cafe_id,
            )
        ):
            raise ConflictError(CAFE_DUPLICATE_NAME_ERROR)

        if (
            current_user.role == UserRole.MANAGER
            and 'is_active' in cafe_in.model_fields_set
            and cafe_in.is_active != cafe.is_active
        ):
            raise ForbiddenError('Managers cannot change cafe activity status.')

        canceled_ids: list[int] = []
        try:
            managers = None
            if 'managers_id' in cafe_in.model_fields_set:
                manager_ids = cafe_in.managers_id or []
                managers = await self._user_crud.get_by_ids(
                    manager_ids,
                    self._session,
                )
                validate_cafe_managers(
                    managers,
                    manager_ids,
                )
            if 'photo_id' in cafe_in.model_fields_set:
                await self._media_service.ensure_exists(cafe_in.photo_id)
            if is_deactivation_transition(
                current_is_active=cafe.is_active, requested_is_active=cafe_in.is_active
            ):
                canceled_ids = await self._booking_service.cancel_future_bookings(cafe_id=cafe.id)

            await self._crud.update_with_managers(
                cafe,
                cafe_in,
                self._session,
                managers,
            )
            await self._session.commit()
        except SQLAlchemyError:
            await self._session.rollback()
            logger.exception(CAFE_UPDATE_FAILED_LOG_MESSAGE)
            raise
        except Exception:
            await self._session.rollback()
            raise

        logger.info(CAFE_UPDATED_LOG_MESSAGE, cafe.id)
        if canceled_ids:
            await notify_canceled_bookings(
                canceled_ids,
                actor=current_user,
                event=BookingNotificationEvent.CANCELED_BY_CAFE_DEACTIVATION,
            )

        return cafe
