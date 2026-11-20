"""Database model of uploaded images."""

import uuid

from sqlalchemy import UUID, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from core.base_model import Base


class Media(Base):
    """The record of an uploaded image; the JPEG file itself is kept on the disk."""

    __tablename__ = 'media'

    id: Mapped[uuid.UUID] = mapped_column(  # type: ignore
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

    def __repr__(self) -> str:
        return f'{super().__repr__()} uploaded_by={self.uploaded_by}, size={self.size}'
