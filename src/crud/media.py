"""Database operations for media."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from crud.base import CRUDBase
from models.media import Media


class CRUDMedia(CRUDBase[Media]):
    """Manage image records independently of file storage.

    Use ``MediaCreate`` for inserts. The service owns the transaction commit.
    """

    async def exists(self, media_id: uuid.UUID, session: AsyncSession) -> bool:
        """Tell whether an active image with the given ID exists."""
        return await self.get(media_id, session, is_active=True) is not None


media_crud = CRUDMedia(Media)
