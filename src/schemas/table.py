from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from schemas.cafe import CafeShortInfo


class TableBase(BaseModel):
    """Базовая схема столика."""

    description: str | None = None
    seat_number: int | None = Field(None, gt=0)


class TableCreate(TableBase):
    """Схема создания столика."""

    seat_number: int = Field(..., gt=0)


class TableUpdate(TableBase):
    """Схема частичного обновления столика."""

    pass


class TableShortInfo(TableBase):
    """Краткая информация о столике."""

    id: int

    model_config = ConfigDict(from_attributes=True)


class TableInfo(TableShortInfo):
    """Полная информация о столике."""

    cafe: CafeShortInfo
    is_active: bool
    created_at: datetime
    updated_at: datetime
