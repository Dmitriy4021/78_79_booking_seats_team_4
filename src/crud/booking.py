from crud.base import CRUDBase
from models.booking import Booking


class CRUDBooking(CRUDBase[Booking]):
    """CRUD operations for the Booking model."""


booking_crud = CRUDBooking(Booking)
