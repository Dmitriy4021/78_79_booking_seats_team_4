from src.crud.base import CRUDBase
from src.models import Booking


class CRUDBooking(CRUDBase[Booking]):
    """CRUD operations for the Booking model."""


booking_crud = CRUDBooking(Booking)
