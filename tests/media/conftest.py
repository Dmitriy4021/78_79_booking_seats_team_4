"""Fixtures used only by the media tests."""

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from services.media.service import MediaService
from services.media.storage import MediaStorage
from tests.media.fakes import FakeMediaCRUD


@pytest.fixture
def crud(monkeypatch: pytest.MonkeyPatch) -> FakeMediaCRUD:
    fake = FakeMediaCRUD()
    monkeypatch.setattr(target='services.media.service.media_crud', name=fake)
    return fake


@pytest.fixture
def storage(tmp_path: Path) -> MediaStorage:
    return MediaStorage(directory=tmp_path / 'media')


@pytest.fixture
def media_service(session: AsyncMock, crud: FakeMediaCRUD, storage: MediaStorage) -> MediaService:
    return MediaService(session, storage)
