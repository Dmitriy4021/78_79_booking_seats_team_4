from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.settings import settings

async_engine = create_async_engine(
    url=settings.db_url,
    pool_pre_ping=True,
)

async_session_maker: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False,
)

DATABASE_ERROR_MESSAGE = 'Failed to perform database operation.'


async def get_session() -> AsyncIterator[AsyncSession]:
    """Get an asynchronous database session (for FastAPI Depends).

    .. caution::

        The session never commits on its own: services should commit explicitly.
    """
    async with async_session_maker() as session:
        try:
            yield session  # noqa: ASYNC119
        except SQLAlchemyError as exc:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=DATABASE_ERROR_MESSAGE,
            ) from exc


SessionDep = Annotated[AsyncSession, Depends(get_session)]
