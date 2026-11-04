from datetime import time, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from schemas.cafe import CafeShortInfo


class TimeSlotBase(BaseModel):
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    description: Optional[str] = None


class TimeSlotCreate(TimeSlotBase):
    start_time: time
    end_time: time


class TimeSlotUpdate(TimeSlotBase):
    pass


class TimeSlotShortInfo(TimeSlotBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class TimeSlotInfo(TimeSlotShortInfo):
    cafe: CafeShortInfo
    is_active: bool
    created_at: datetime
    updated_at: datetime
