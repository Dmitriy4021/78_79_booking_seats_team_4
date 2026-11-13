"""Fakes for the media tests."""

import uuid
from types import SimpleNamespace

from sqlalchemy.exc import SQLAlchemyError

from schemas.media import MediaCreate


class FakeMediaCRUD:
    def __init__(self) -> None:
        self.items: dict[uuid.UUID, SimpleNamespace] = {}
        self.fail_on_create = False

    async def create(self, obj_in: MediaCreate, session: object) -> SimpleNamespace:
        if self.fail_on_create:
            raise SQLAlchemyError('simulated database failure')
        media = SimpleNamespace(
            id=uuid.uuid4(),
            data=obj_in.data,
            size=len(obj_in.data),
            uploaded_by=obj_in.uploaded_by,
            is_active=True,
        )
        self.items[media.id] = media
        return media

    async def get_data(self, media_id: uuid.UUID, session: object) -> bytes | None:
        media = self.items.get(media_id)
        return media.data if media and media.is_active else None

    async def exists(self, media_id: uuid.UUID, session: object) -> bool:
        media = self.items.get(media_id)
        return bool(media and media.is_active)
