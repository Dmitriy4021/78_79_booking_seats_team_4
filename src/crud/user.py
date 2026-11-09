from src.crud.base import CRUDBase
from src.models.user import User


class CRUDUser(CRUDBase[User]):
    """CRUD operations for the User model."""


user_crud = CRUDUser(User)
