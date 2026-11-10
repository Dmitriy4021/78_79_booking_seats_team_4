from crud.base import CRUDBase
from models.time_slot import TimeSlot


class CRUDTimeSlot(CRUDBase[TimeSlot]):
    """CRUD operations for the TimeSlot model."""


time_slot_crud = CRUDTimeSlot(TimeSlot)
