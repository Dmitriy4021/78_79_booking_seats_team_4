from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from crud.base import CRUDBase
from models.cafe import Cafe
from models.table import Table
from schemas.table import TableCreate


class CRUDTable(CRUDBase[Table]):
    """CRUD operations for the Table model."""

    async def get_by_cafe(
        self,
        cafe_id: int,
        session: AsyncSession,
        is_active: bool | None = None,
    ) -> list[Table]:
        """Get all tables of a cafe."""
        query = (
            select(Table)
            .options(selectinload(Table.cafe))
            .where(Table.cafe_id == cafe_id)
        )

        if is_active is not None:
            query = query.where(Table.is_active == is_active)

        return list((await session.execute(query)).scalars().all())

    async def get_by_id_and_cafe(
        self,
        table_id: int,
        cafe_id: int,
        session: AsyncSession,
        is_active: bool | None = True,
    ) -> Table | None:
        """Get a table by ID and cafe ID."""
        query = (
            select(Table)
            .options(selectinload(Table.cafe))
            .where(
                Table.id == table_id,
                Table.cafe_id == cafe_id,
            )
        )
        if is_active is not None:
            query = query.where(Table.is_active == is_active)
        return (await session.execute(query)).scalars().first()

    async def create_for_cafe(
        self,
        cafe: Cafe,
        obj_in: TableCreate,
        session: AsyncSession,
    ) -> Table:
        """Create a table for a cafe."""
        db_obj = Table(
            **obj_in.model_dump(),
            cafe=cafe,
        )
        session.add(db_obj)
        await session.flush()
        return db_obj


table_crud = CRUDTable(Table)
