from crud.base import CRUDBase
from models.table import Table


class CRUDTable(CRUDBase[Table]):
    """CRUD operations for the Table model."""


table_crud = CRUDTable(Table)
