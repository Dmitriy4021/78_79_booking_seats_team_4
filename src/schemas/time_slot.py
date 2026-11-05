from datetime import datetime, time

from pydantic import BaseModel, ConfigDict

from schemas.cafe import CafeShortInfo


class TimeSlotBase(BaseModel):
    """Базовая схема временного слота."""

    start_time: time | None = None
    end_time: time | None = None
    description: str | None = None


class TimeSlotCreate(TimeSlotBase):
    """Схема создания временного слота."""

    start_time: time
    end_time: time


class TimeSlotUpdate(TimeSlotBase):
    """Схема частичного обновления временного слота."""

    pass


class TimeSlotShortInfo(TimeSlotBase):
    """Краткая информация о временном слоте."""

    id: int

    model_config = ConfigDict(from_attributes=True)


class TimeSlotInfo(TimeSlotShortInfo):
    """Полная информация о временном слоте."""

    cafe: CafeShortInfo
    is_active: bool
    created_at: datetime
    updated_at: datetime
