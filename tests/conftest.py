"""Generic fixtures shared by all tests."""

import os
import tempfile
from collections.abc import AsyncIterator, Iterator
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from tests.typings import LoginAs

os.environ.setdefault('POSTGRES_USER', 'test')
os.environ.setdefault('POSTGRES_PASSWORD', 'test')
os.environ.setdefault('POSTGRES_DB', 'test')
os.environ['LOG_DIR'] = tempfile.mkdtemp(prefix='test-logs-')

from core.enums import UserRole
from models.user import User


def make_user(role: UserRole, user_id: int = 1) -> User:
    """Build a test user."""
    return User(
        id=user_id,
        username=f'{role.value.lower()}_{user_id}',
        email=f'{role.value.lower()}_{user_id}@example.com',
        password_hash='not-a-real-hash',
        role=role,
    )


@pytest.fixture
def admin() -> User:
    return make_user(role=UserRole.ADMIN, user_id=1)


@pytest.fixture
def manager() -> User:
    return make_user(role=UserRole.MANAGER, user_id=2)


@pytest.fixture
def regular_user() -> User:
    return make_user(role=UserRole.USER, user_id=3)


@pytest.fixture
def session() -> AsyncMock:
    """A mocked async DB session."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def app() -> Iterator[FastAPI]:
    """The real application.

    Dependency overrides are removed after each test.
    """
    from main import app as fastapi_app

    yield fastapi_app
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    """An HTTP client talking to the app."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url='http://test',
    ) as http_client:
        yield http_client


@pytest.fixture
def login_as(app: FastAPI) -> LoginAs:
    """Choose who ``get_current_user`` returns.

    ``None`` removes the override.
    """
    from dependencies.user import get_current_user

    def _login(user: User | None) -> None:
        if user is None:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = lambda: user

    return _login


@pytest.fixture
def as_admin(login_as: LoginAs, admin: User) -> User:
    """Login as an admin."""
    login_as(admin)
    return admin


@pytest.fixture
def as_manager(login_as: LoginAs, manager: User) -> User:
    """Login as a manager."""
    login_as(manager)
    return manager


@pytest.fixture
def as_regular_user(login_as: LoginAs, regular_user: User) -> User:
    """Login as a regular user."""
    login_as(regular_user)
    return regular_user
