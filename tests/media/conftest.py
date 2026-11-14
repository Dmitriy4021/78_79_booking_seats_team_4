"""Fixtures used only by the media tests."""

from unittest.mock import AsyncMock

import pytest

from services.media import MediaService
from tests.media.fakes import FakeMediaCRUD


@pytest.fixture
def crud(monkeypatch: pytest.MonkeyPatch) -> FakeMediaCRUD:
    fake = FakeMediaCRUD()
    monkeypatch.setattr('services.media.media_crud', fake)
    return fake


@pytest.fixture
def media_service(session: AsyncMock, crud: FakeMediaCRUD) -> MediaService:
    return MediaService(session)
