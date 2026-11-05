from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CafeBase(BaseModel):
    """Базовая схема кафе."""

    name: str | None = Field(None, min_length=1, max_length=255)
    address: str | None = Field(None, min_length=1, max_length=255)
    phone: str | None = Field(None, min_length=1, max_length=20)
    description: str | None = None
    photo_id: UUID | None = None


class CafeCreate(CafeBase):
    """Схема создания кафе."""

    name: str = Field(..., min_length=1, max_length=255)
    address: str = Field(..., min_length=1, max_length=255)
    phone: str = Field(..., min_length=1, max_length=20)
    # managers_id: list[int]


class CafeUpdate(CafeBase):
    """Схема частичного обновления кафе."""

    pass


class CafeShortInfo(CafeBase):
    """Краткая информация о кафе."""

    id: int

    model_config = ConfigDict(from_attributes=True)


class CafeInfo(CafeShortInfo):
    """Полная информация о кафе."""

    # managers: list['UserShortInfo'] # каждый менеджер
    is_active: bool
    created_at: datetime
    updated_at: datetime
