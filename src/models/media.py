"""Database model of uploaded images."""

import uuid

from sqlalchemy import UUID, ForeignKey, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column

from core.base_model import Base


class Media(Base):
    """An uploaded image, stored in the database as the bytes of a JPEG file.

    Attributes
    ----------
    id
        Primary key, the public identifier of the image.
    uploaded_by
        ID of the user (an administrator or a manager) who uploaded the image.
        Becomes ``None`` if that user is deleted.
    size
        Size of ``data`` in bytes.
    data
        The JPEG file itself. It is *deferred*: it is not loaded together with the rest of the
        record, so inspecting images stays cheap. Fetch it explicitly, e.g. with
        ``media_crud.get_data``.
    is_active
        Inherited from ``Base``. An inactive image is treated as if it did not exist.
    created_at
        Inherited from ``Base``.
    updated_at
        Inherited from ``Base``.

    Notes
    -----
    Images are kept in the database (as ``bytes`` data) and not on disk.
    """

    __tablename__ = 'media'

    # Unlike other tables (which use integer IDs), images are identified by a UUID4, so ``id`` needs
    # an override (LSP violation, but it's harmless here).
    id: Mapped[uuid.UUID] = mapped_column(  # type: ignore ; invalid-attribute-override.
        UUID,
        primary_key=True,
        default=uuid.uuid4,
        sort_order=-1,
    )
    uploaded_by: Mapped[int | None] = mapped_column(
        ForeignKey(
            column='users.id',
            ondelete='SET NULL',
        ),
    )
    size: Mapped[int] = mapped_column()
    data: Mapped[bytes] = mapped_column(
        LargeBinary,
        deferred=True,
    )

    def __repr__(self) -> str:
        return f'{super().__repr__()} uploaded_by={self.uploaded_by}, size={self.size}'
