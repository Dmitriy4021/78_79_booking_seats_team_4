from collections.abc import Iterable
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.enums import UserRole
from crud.base import CRUDBase
from models.cafe import Cafe, cafe_managers
from models.user import User
from schemas.cafe import CafeCreate, CafeUpdate


class Contact(NamedTuple):
    """The user's contact data that is needed to send them a notification."""

    id: int
    username: str
    email: str


def to_contacts(rows: Iterable[tuple[int, str, str | None]]) -> list[Contact]:
    """Turn ``(id, username, email)`` rows into contacts, skipping users without an e-mail."""
    return [Contact(user_id, username, email) for user_id, username, email in rows if email]


class CRUDCafe(CRUDBase[Cafe]):
    """CRUD operations for the Cafe model."""

    async def create_with_managers(
        self,
        obj_in: CafeCreate,
        session: AsyncSession,
        managers: list[User],
    ) -> Cafe:
        """Create a cafe and assign its managers."""
        cafe_data = obj_in.model_dump(exclude={'managers_id'})

        db_obj = Cafe(
            **cafe_data,
            managers=managers,
        )
        session.add(db_obj)
        await session.flush()

        return db_obj

    async def update_with_managers(
        self,
        db_obj: Cafe,
        obj_in: CafeUpdate,
        session: AsyncSession,
        managers: list[User] | None = None,
    ) -> Cafe:
        """Update a cafe and its managers."""
        update_data = obj_in.model_dump(
            exclude_unset=True,
            exclude={'managers_id'},
        )

        for field, value in update_data.items():
            setattr(db_obj, field, value)

        if managers is not None:
            db_obj.managers = managers

        await session.flush()
        return db_obj

    async def get_with_managers(
        self,
        cafe_id: int,
        session: AsyncSession,
        is_active: bool | None = True,
    ) -> Cafe | None:
        """Get a cafe with its managers."""
        query = select(Cafe).options(selectinload(Cafe.managers)).where(Cafe.id == cafe_id)
        if is_active is not None:
            query = query.where(Cafe.is_active == is_active)
        return (await session.execute(query)).scalars().first()

    async def get_multi(
        self,
        session: AsyncSession,
        is_active: bool | None = None,
    ) -> list[Cafe]:
        """Get all cafes with their managers."""
        query = select(Cafe).options(
            selectinload(Cafe.managers),
        )
        if is_active is not None:
            query = query.where(Cafe.is_active == is_active)

        return list((await session.execute(query)).scalars().all())

    async def get_by_name(
        self,
        name: str,
        session: AsyncSession,
        exclude_id: int | None = None,
    ) -> bool:
        """Return whether a cafe with this name already exists."""
        query = select(Cafe.id).where(Cafe.name == name)

        if exclude_id is not None:
            query = query.where(Cafe.id != exclude_id)

        return bool(await session.scalar(select(query.exists())))

    async def get_by_manager(
        self,
        manager_id: int,
        session: AsyncSession,
        is_active: bool | None = None,
    ) -> list[Cafe]:
        """Get all cafes assigned to a manager."""
        query = (
            select(Cafe)
            .join(cafe_managers, Cafe.id == cafe_managers.c.cafe_id)
            .options(selectinload(Cafe.managers))
            .where(cafe_managers.c.manager_id == manager_id)
        )

        if is_active is not None:
            query = query.where(Cafe.is_active == is_active)

        return list((await session.execute(query)).scalars().unique().all())

    async def is_cafe_manager(
        self,
        cafe_id: int,
        manager_id: int,
        session: AsyncSession,
    ) -> bool:
        """Return whether the manager is linked to the cafe.

        Check only the association; user roles and access rules are handled
        by the service.
        """
        manager_query = select(cafe_managers.c.manager_id).where(
            cafe_managers.c.cafe_id == cafe_id,
            cafe_managers.c.manager_id == manager_id,
        )
        manager_exists = await session.scalar(select(manager_query.exists()))
        return bool(manager_exists)

    async def get_manager_contacts(
        self,
        cafe_id: int,
        session: AsyncSession,
    ) -> list[Contact]:
        """Get e-mail contacts of the active managers of the cafe."""
        statement = (
            select(User.id, User.username, User.email)
            .join(target=cafe_managers, onclause=cafe_managers.c.manager_id == User.id)
            .where(
                cafe_managers.c.cafe_id == cafe_id,
                User.is_active.is_(other=True),
                User.email.is_not(other=None),
                User.role == UserRole.MANAGER,
            )
            .order_by(User.id)
        )
        rows = (await session.execute(statement)).all()
        return to_contacts(rows)


cafe_crud = CRUDCafe(Cafe)
