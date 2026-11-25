from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.enums import UserRole
from crud.cafe import cafe_crud
from crud.table import table_crud
from exceptions import NotFoundError
from models.table import Table
from models.user import User
from schemas.table import TableCreate, TableUpdate
from services.filters import get_active_filter
from services.permissions import check_cafe_manager
from services.validators import get_object_or_error

TABLE_CREATED_LOG_MESSAGE = 'Table created: id={}'
TABLE_CREATE_FAILED_LOG_MESSAGE = 'Database error while creating a table.'
TABLE_UPDATED_LOG_MESSAGE = 'Table updated: id={}'
TABLE_UPDATE_FAILED_LOG_MESSAGE = 'Database error while updating a table.'


class TableService:
    """Business logic for tables."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._crud = table_crud
        self._cafe_crud = cafe_crud

    async def get_tables_by_cafe(
        self,
        cafe_id: int,
        current_user: User,
        show_active: bool | None = None,
    ) -> list[Table]:
        """Get all tables of a cafe."""
        cafe_is_active = True if current_user.role == UserRole.USER else None
        cafe = await get_object_or_error(
            session=self._session,
            crud=self._cafe_crud,
            obj_id=cafe_id,
            is_active=cafe_is_active,
        )

        if current_user.role == UserRole.MANAGER and (show_active is False or not cafe.is_active):
            await check_cafe_manager(cafe_id, current_user, self._session)

        is_active = get_active_filter(
            role=current_user.role,
            show_active=show_active,
        )

        return await self._crud.get_by_cafe(
            cafe_id=cafe_id,
            session=self._session,
            is_active=is_active,
        )

    async def get_table_by_id(
        self,
        cafe_id: int,
        table_id: int,
        current_user: User,
    ) -> Table:
        """Get a table by ID within a cafe."""
        cafe_is_active = True if current_user.role == UserRole.USER else None
        cafe = await get_object_or_error(
            session=self._session,
            crud=self._cafe_crud,
            obj_id=cafe_id,
            is_active=cafe_is_active,
        )

        table = await self._crud.get_by_id_and_cafe(
            table_id=table_id,
            cafe_id=cafe_id,
            session=self._session,
            is_active=True if current_user.role == UserRole.USER else None,
        )

        if table is None:
            raise NotFoundError(f'Table with ID {table_id} not found.')

        if current_user.role == UserRole.MANAGER and (not cafe.is_active or not table.is_active):
            if not await self._cafe_crud.is_cafe_manager(
                cafe_id, current_user.id, self._session
            ):
                raise NotFoundError(f'Table with ID {table_id} not found.')

        return table

    async def create_table(
        self,
        cafe_id: int,
        table_in: TableCreate,
        current_user: User,
    ) -> Table:
        """Create a table for a cafe."""
        await check_cafe_manager(cafe_id, current_user, self._session)

        cafe = await get_object_or_error(
            session=self._session,
            crud=self._cafe_crud,
            obj_id=cafe_id,
        )

        try:
            table = await self._crud.create_for_cafe(
                cafe=cafe,
                obj_in=table_in,
                session=self._session,
            )
            await self._session.commit()
        except SQLAlchemyError:
            await self._session.rollback()
            logger.exception(TABLE_CREATE_FAILED_LOG_MESSAGE)
            raise
        except Exception:
            await self._session.rollback()
            raise

        logger.info(TABLE_CREATED_LOG_MESSAGE, table.id)

        return table

    async def update_table(
        self,
        cafe_id: int,
        table_id: int,
        table_in: TableUpdate,
        current_user: User,
    ) -> Table:
        """Update a table."""
        await check_cafe_manager(cafe_id, current_user, self._session)

        table = await self._crud.get_by_id_and_cafe(
            table_id=table_id,
            cafe_id=cafe_id,
            session=self._session,
            is_active=None,
        )
        if table is None:
            raise NotFoundError(f'Table with ID {table_id} not found.')

        try:
            await self._crud.update(table, table_in, self._session)
            await self._session.commit()
        except SQLAlchemyError:
            await self._session.rollback()
            logger.exception(TABLE_UPDATE_FAILED_LOG_MESSAGE)
            raise
        except Exception:
            await self._session.rollback()
            raise

        logger.info(TABLE_UPDATED_LOG_MESSAGE, table.id)

        return table
