from crud.base import CRUDBase
from models.user import User


class CRUDUser(CRUDBase[User]):
    """CRUD operations for the User model."""


user_crud = CRUDUser(User)
