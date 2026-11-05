from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import async_session_maker


async def get_session() -> AsyncIterator[AsyncSession]:
    """Get an asynchronous database session (for FastAPI Depends).

    .. caution::

        The session never commits on its own: services should commit explicitly.
    """
    async with async_session_maker() as session:
        yield session  # ruff: ignore[ASYNC119]


SessionDep = Annotated[AsyncSession, Depends(get_session)]
