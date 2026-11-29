from crud.cafe_related import CRUDCafeRelated
from models.table import Table
from schemas.table import TableCreate


class CRUDTable(CRUDCafeRelated[Table, TableCreate]):
    """CRUD operations for the Table model."""


table_crud = CRUDTable(Table)
