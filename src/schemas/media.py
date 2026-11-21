"""Schemas of the media API."""

import uuid

from schemas.base import BaseSchema


class MediaCreate(BaseSchema):
    """Data to store a new image record (internal, not a part of the API).

    It is needed to be compatible with ``CRUDBase.create``.

    Attributes
    ----------
    size
        Size of the (already converted) image file in bytes.
    uploaded_by
        ID of the user who uploads the image, ``None`` if unknown.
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
