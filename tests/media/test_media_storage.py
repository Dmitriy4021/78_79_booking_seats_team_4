"""Tests for ``MediaStorage``: it works with real files in a temporary directory."""

import uuid
from pathlib import Path

import pytest

from services.media.storage import MediaStorage, MediaStorageError
from tests.media.helpers import stored_files

DATA = b'\xff\xd8\xff fake jpeg'


async def test_save_creates_the_directory_and_the_file(storage: MediaStorage) -> None:
    media_id = uuid.uuid4()
    assert not storage.directory.exists()

    await storage.save(media_id, DATA)

    assert storage.path_for(media_id).read_bytes() == DATA
    assert await storage.exists(media_id)


async def test_save_leaves_no_temporary_files(storage: MediaStorage) -> None:
    media_id = uuid.uuid4()

    await storage.save(media_id, DATA)

    assert stored_files(storage) == [storage.path_for(media_id)]


async def test_exists_is_false_for_an_unknown_id(storage: MediaStorage) -> None:
    assert not await storage.exists(uuid.uuid4())


async def test_discard_removes_the_file(storage: MediaStorage) -> None:
    media_id = uuid.uuid4()
    await storage.save(media_id, DATA)

    await storage.discard(media_id)

    assert not await storage.exists(media_id)


async def test_discard_of_a_missing_file_is_fine(storage: MediaStorage) -> None:
    await storage.discard(uuid.uuid4())


async def test_save_failure_is_reported_and_leaves_nothing_behind(tmp_path: Path) -> None:
    blocker = tmp_path / 'not-a-directory'
    blocker.write_bytes(b'x')
    storage = MediaStorage(blocker / 'media')

    with pytest.raises(MediaStorageError):
        await storage.save(uuid.uuid4(), DATA)

    assert blocker.read_bytes() == b'x'


async def test_a_failed_write_does_not_replace_an_existing_file(
    monkeypatch: pytest.MonkeyPatch, storage: MediaStorage
) -> None:
    media_id = uuid.uuid4()
    await storage.save(media_id, DATA)

    def broken_replace(self: Path, target: Path) -> Path:
        raise OSError('simulated failure while renaming')

    monkeypatch.setattr(Path, 'replace', broken_replace)

    with pytest.raises(MediaStorageError):
        await storage.save(media_id, b'new content')

    monkeypatch.undo()
    assert storage.path_for(media_id).read_bytes() == DATA
    assert stored_files(storage) == [storage.path_for(media_id)]
