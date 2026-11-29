"""Schemas of the media API."""

import uuid

from schemas.base import BaseSchema


class MediaCreate(BaseSchema):
    """Describe a converted image for insertion through ``CRUDBase.create``.

    Store the converted file size in bytes and the uploader ID if known.
    """

    size: int
    uploaded_by: int | None = None


class MediaInfo(BaseSchema):
    """Response of ``POST /media``.

    Attributes
    ----------
    media_id
        ID (UUID4) of the stored image.
    """

    media_id: uuid.UUID
