from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import async_session_maker


async def get_session() -> AsyncIterator[AsyncSession]:
    """Get an asynchronous database session (for FastAPI Depends)."""
    async with async_session_maker() as session:
        try:
            yield session  # ruff: ignore[ASYNC119]
            await session.commit()
        except SQLAlchemyError as error:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Database error',
            ) from error
        finally:
            await session.close()


SessionDep = Annotated[AsyncSession, Depends(get_session)]
