from src.crud.base import CRUDBase
from src.models import TimeSlot


class CRUDTimeSlot(CRUDBase[TimeSlot]):
    """CRUD operations for the TimeSlot model."""


time_slot_crud = CRUDTimeSlot(TimeSlot)
