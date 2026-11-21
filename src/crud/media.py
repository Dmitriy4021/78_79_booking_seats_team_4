"""Database operations for media."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from crud.base import CRUDBase
from models.media import Media


class CRUDMedia(CRUDBase[Media]):
    """CRUD operations for the Media model.

    Most of those operations come from the parent class. Some notes:

    * ``.create(MediaCreate(...), session)`` - need to use ``MediaCreate``.
    * ``.get(media_id, session, is_active=True)`` returns the image record (the file is not read).

    Notes
    -----
    Accordingly to our ``get_session`` redesign, CRUD never commits: that is a service-level job.
    """

    async def exists(self, media_id: uuid.UUID, session: AsyncSession) -> bool:
        """Tell whether an active image with the given ID exists."""
        return await self.get(media_id, session, is_active=True) is not None


media_crud = CRUDMedia(Media)
