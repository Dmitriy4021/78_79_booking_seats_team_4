from crud.cafe_related import CRUDCafeRelated
from models.time_slot import TimeSlot
from schemas.time_slot import TimeSlotCreate


class CRUDTimeSlot(CRUDCafeRelated[TimeSlot, TimeSlotCreate]):
    """CRUD operations for the TimeSlot model."""


time_slot_crud = CRUDTimeSlot(TimeSlot)
