from datetime import datetime
from typing import Optional
from schemas.cafe import CafeShortInfo
from pydantic import BaseModel, ConfigDict, Field


class TableBase(BaseModel):
    description: Optional[str] = None
    seat_number: Optional[int] = Field(None, gt=0)


class TableCreate(TableBase):
    seat_number: int = Field(..., gt=0)


class TableUpdate(TableBase):
    pass


class TableShortInfo(TableBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class TableInfo(TableShortInfo):
    cafe: 'CafeShortInfo'
    is_active: bool
    created_at: datetime
    updated_at: datetime
