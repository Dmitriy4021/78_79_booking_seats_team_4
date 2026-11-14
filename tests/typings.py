"""Type aliases shared by tests."""

from collections.abc import Callable

from models.user import User

LoginAs = Callable[[User | None], None]
