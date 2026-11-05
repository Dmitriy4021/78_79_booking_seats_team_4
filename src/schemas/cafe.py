from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class CafeBase(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    address: Optional[str] = Field(None, min_length=1, max_length=255)
    phone: Optional[str] = Field(None, min_length=1, max_length=20)
    description: Optional[str] = None
    photo_id: Optional[UUID] = None


class CafeCreate(CafeBase):
    name: str = Field(..., min_length=1, max_length=255)
    address: str = Field(..., min_length=1, max_length=255)
    phone: str = Field(..., min_length=1, max_length=20)
    # managers_id: list[int]


class CafeUpdate(CafeBase):
    pass


class CafeShortInfo(CafeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class CafeInfo(CafeShortInfo):
    # managers: list['UserShortInfo'] # каждый менеджер
    is_active: bool
    created_at: datetime
    updated_at: datetime
