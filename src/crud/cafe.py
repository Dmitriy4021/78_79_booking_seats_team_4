from crud.base import CRUDBase
from models.cafe import Cafe


class CRUDCafe(CRUDBase[Cafe]):
    """CRUD operations for the Cafe model."""


cafe_crud = CRUDCafe(Cafe)
