"""Database operations for media."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from crud.base import CRUDBase
from models.media import Media


class CRUDMedia(CRUDBase[Media]):
    """CRUD operations for the Media model.

    Most of those operations come from the parent class. Some notes:

    * ``.create(MediaCreate(...), session)`` - need to use ``MediaCreate``.
    * ``.get(media_id, session, is_active=True)`` returns the image record without loading its bytes.

    Notes
    -----
    Accordingly to our ``get_session`` redesign, CRUD never commits: that is a service-level job.
    """

    async def get_data(self, media_id: uuid.UUID, session: AsyncSession) -> bytes | None:
        """Return the bytes of an image.

        Parameters
        ----------
        media_id
            ID of the image.
        session
            The database session to run the query in.

        Returns
        -------
        bytes | None
            The JPEG file, or ``None`` if there is no such image or it is not active.
        """
        statement = select(self.model.data).where(
            self.model.id == media_id,
            self.model.is_active.is_(other=True),
        )
        return (await session.execute(statement)).scalar_one_or_none()

    async def exists(self, media_id: uuid.UUID, session: AsyncSession) -> bool:
        """Tell whether an active image with the given ID exists.

        Parameters
        ----------
        media_id
            ID of the image.
        session
            The database session to run the query in.

        Returns
        -------
        bool
            ``True`` if the image exists and is active, ``False`` otherwise.

        Notes
        -----
        Unlike ``get_data``, this does not read the image bytes, so it is a cheap way to check
        for an image existence.
        """
        return await self.get(media_id, session, is_active=True) is not None


media_crud = CRUDMedia(Media)
