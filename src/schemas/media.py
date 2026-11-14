"""Schemas of the media API."""

import uuid

from pydantic import computed_field

from schemas.base import BaseSchema


class MediaCreate(BaseSchema):
    """Data to store a new image.

    internal, not a part of the API.
    It is needed to be compatible with ``CRUDBase.create``:

    .. code-block:: python

        media_crud.create(MediaCreate(...), session)

    Attributes
    ----------
    data
        The JPEG file. It *must* already be validated and converted.
    uploaded_by
        ID of the user who uploads the image, ``None`` if unknown (e.g. deleted user).
    size
        Size of ``data`` in bytes.
    """

    data: bytes
    uploaded_by: int | None = None

    @computed_field
    @property
    def size(self) -> int:
        """Size of ``data`` in bytes."""
        return len(self.data)


class MediaInfo(BaseSchema):
    """Response of ``POST /media``.

    Attributes
    ----------
    media_id
        ID (UUID4) of the stored image.
    """

    media_id: uuid.UUID
