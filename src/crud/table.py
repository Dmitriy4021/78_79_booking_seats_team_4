from src.crud.base import CRUDBase
from src.models import Table


class CRUDTable(CRUDBase[Table]):
    """CRUD operations for the Table model."""


table_crud = CRUDTable(Table)
