from src.crud.base import CRUDBase
from src.models import Cafe


class CRUDCafe(CRUDBase[Cafe]):
    """CRUD operations for the Cafe model."""


cafe_crud = CRUDCafe(Cafe)
