import uuid
from sqlalchemy import String, UUID
from sqlalchemy.orm import Mapped, mapped_column
from core.base_model import Base


class Cafe(Base):
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str | None] = mapped_column(String(), nullable=True,)
    photo_id: Mapped[uuid.UUID | None] = mapped_column(UUID, nullable=True)
    # managers_id:
