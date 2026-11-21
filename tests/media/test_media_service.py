"""Tests for ``MediaService`` (business rules), with a fake CRUD and a mocked session."""

import uuid
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from core.settings import settings
from exceptions.base import BadRequestError, NotFoundError, UnprocessableError
from models.user import User
from services.media.service import (
    EMPTY_FILE_ERROR_MESSAGE,
    MISSING_REFERENCE_ERROR_MESSAGE,
    NOT_FOUND_ERROR_MESSAGE,
    SAVE_ERROR_MESSAGE,
    TOO_LARGE_ERROR_MESSAGE,
    MediaService,
)
from services.media.storage import MediaStorage, MediaStorageError
from tests.media.fakes import FakeMediaCRUD
from tests.media.helpers import JPEG_MAGIC, describe, make_image_bytes, stored_files
from utils.images import ImageSaveError

PNG = make_image_bytes('PNG', size=(30, 20), mode='RGBA')


def assert_rejected_for_content(exc_info: pytest.ExceptionInfo[BadRequestError]) -> None:
    """The file was rejected because of what is in it (not for being empty or too large)."""
    message = exc_info.value.message
    assert message != EMPTY_FILE_ERROR_MESSAGE
    assert 'too large' not in message


# --- UPLOAD: SUCCESS ----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    argnames='user_fixture',
    argvalues=['admin', 'manager'],
)
async def test_admin_and_manager_can_upload(
    request: pytest.FixtureRequest,
    user_fixture: str,
    media_service: MediaService,
    crud: FakeMediaCRUD,
    storage: MediaStorage,
    session: AsyncMock,
) -> None:
    user: User = request.getfixturevalue(user_fixture)

    media = await media_service.upload(user, PNG)

    stored = crud.items[media.id]
    data = storage.path_for(media.id).read_bytes()
    assert stored.uploaded_by == user.id
    assert data.startswith(JPEG_MAGIC)  # PNG was converted to JPEG.
    assert describe(data) == ('JPEG', 'RGB', (30, 20))
    assert stored.size == len(data)
    assert stored_files(storage) == [storage.path_for(media.id)]  # no temporary files are left
    session.commit.assert_awaited_once()


async def test_file_is_on_the_disk_before_the_commit(
    media_service: MediaService, admin: User, storage: MediaStorage, session: AsyncMock
) -> None:
    files_at_commit: list[int] = []

    async def commit() -> None:
        files_at_commit.append(len(stored_files(storage)))

    session.commit.side_effect = commit

    await media_service.upload(admin, PNG)

    assert files_at_commit == [1]  # a committed record always has its file


# --- UPLOAD: REJECTION --------------------------------------------------------------------------------------


async def test_empty_file_is_rejected(media_service: MediaService, admin: User) -> None:
    with pytest.raises(BadRequestError) as exc_info:
        await media_service.upload(admin, b'')

    assert exc_info.value.message == EMPTY_FILE_ERROR_MESSAGE


async def test_size_limit_boundary(
    monkeypatch: pytest.MonkeyPatch, media_service: MediaService, admin: User
) -> None:
    monkeypatch.setattr(settings, 'media_max_bytes', 100)

    # One byte over the limit -> "too large"
    with pytest.raises(BadRequestError) as too_large:
        await media_service.upload(admin, b'x' * 101)
    assert too_large.value.message == TOO_LARGE_ERROR_MESSAGE.format(size='100 bytes')

    # exactly at the limit doesn't fail with size (but then fails as "not an image").
    with pytest.raises(BadRequestError) as at_limit:
        await media_service.upload(admin, b'x' * 100)
    assert_rejected_for_content(at_limit)


@pytest.mark.parametrize(
    argnames='data',
    argvalues=[
        b'plain text, not an image',
        make_image_bytes('GIF', size=(8, 8)),
        make_image_bytes('WEBP', size=(8, 8)),
    ],
)
async def test_non_jpeg_png_data_is_rejected(
    data: bytes,
    media_service: MediaService,
    admin: User,
    crud: FakeMediaCRUD,
    storage: MediaStorage,
    session: AsyncMock,
) -> None:
    with pytest.raises(BadRequestError) as exc_info:
        await media_service.upload(admin, data)

    assert_rejected_for_content(exc_info)
    assert not crud.items
    assert stored_files(storage) == []
    session.commit.assert_not_awaited()


async def test_too_many_pixels_is_rejected(
    monkeypatch: pytest.MonkeyPatch, media_service: MediaService, admin: User
) -> None:
    monkeypatch.setattr(settings, 'media_max_pixels', 100)

    with pytest.raises(BadRequestError) as exc_info:
        await media_service.upload(admin, make_image_bytes('PNG', size=(20, 20)))

    assert 'too many pixels' in exc_info.value.message


# --- UPLOAD: FAILURES ---------------------------------------------------------------------------------------


async def test_database_failure_rolls_back(
    media_service: MediaService,
    admin: User,
    crud: FakeMediaCRUD,
    storage: MediaStorage,
    session: AsyncMock,
) -> None:
    crud.fail_on_create = True

    with pytest.raises(UnprocessableError) as exc_info:
        await media_service.upload(admin, PNG)

    assert exc_info.value.message == SAVE_ERROR_MESSAGE
    assert stored_files(storage) == []  # nothing was written
    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()


async def test_commit_failure_removes_the_file(
    media_service: MediaService, admin: User, storage: MediaStorage, session: AsyncMock
) -> None:
    session.commit.side_effect = SQLAlchemyError('simulated commit failure')

    with pytest.raises(UnprocessableError) as exc_info:
        await media_service.upload(admin, PNG)

    assert exc_info.value.message == SAVE_ERROR_MESSAGE
    assert stored_files(storage) == []
    session.rollback.assert_awaited_once()


async def test_file_write_failure_rolls_back(
    monkeypatch: pytest.MonkeyPatch,
    media_service: MediaService,
    admin: User,
    storage: MediaStorage,
    session: AsyncMock,
) -> None:
    async def broken_save(media_id: uuid.UUID, data: bytes) -> None:
        raise MediaStorageError('simulated')

    monkeypatch.setattr(storage, 'save', broken_save)

    with pytest.raises(UnprocessableError) as exc_info:
        await media_service.upload(admin, PNG)

    assert exc_info.value.message == SAVE_ERROR_MESSAGE
    assert stored_files(storage) == []
    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()


async def test_conversion_failure_is_a_save_error(
    monkeypatch: pytest.MonkeyPatch, media_service: MediaService, admin: User, crud: FakeMediaCRUD
) -> None:
    def broken(*_args: object, **_kwargs: object) -> bytes:
        raise ImageSaveError('simulated')

    monkeypatch.setattr('services.media.service.convert_to_jpeg', broken)

    with pytest.raises(UnprocessableError) as exc_info:
        await media_service.upload(admin, PNG)

    assert exc_info.value.message == SAVE_ERROR_MESSAGE
    assert not crud.items


# --- GET_IMAGE ----------------------------------------------------------------------------------------------


async def test_get_image_path_points_to_the_stored_file(
    media_service: MediaService, admin: User, storage: MediaStorage
) -> None:
    media = await media_service.upload(admin, PNG)

    path = await media_service.get_image_path(media.id)

    assert path == storage.path_for(media.id)
    assert path.read_bytes().startswith(JPEG_MAGIC)


async def test_get_image_path_unknown_id(media_service: MediaService) -> None:
    with pytest.raises(NotFoundError) as exc_info:
        await media_service.get_image_path(uuid.uuid4())

    assert exc_info.value.message == NOT_FOUND_ERROR_MESSAGE


async def test_get_image_path_inactive_is_not_found(
    media_service: MediaService, admin: User, crud: FakeMediaCRUD
) -> None:
    media = await media_service.upload(admin, PNG)
    crud.items[media.id].is_active = False

    with pytest.raises(NotFoundError) as exc_info:
        await media_service.get_image_path(media.id)

    assert exc_info.value.message == NOT_FOUND_ERROR_MESSAGE


async def test_get_image_path_is_not_found_when_the_file_is_missing(
    media_service: MediaService, admin: User, storage: MediaStorage
) -> None:
    media = await media_service.upload(admin, PNG)
    storage.path_for(media.id).unlink()

    with pytest.raises(NotFoundError) as exc_info:
        await media_service.get_image_path(media.id)

    assert exc_info.value.message == NOT_FOUND_ERROR_MESSAGE


async def test_default_storage_uses_the_configured_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, session: AsyncMock, admin: User, crud: FakeMediaCRUD
) -> None:
    monkeypatch.setattr(settings, 'media_dir', tmp_path / 'configured')

    media = await MediaService(session).upload(admin, PNG)

    assert (tmp_path / 'configured' / f'{media.id}.jpg').is_file()


async def test_too_large_message_names_the_limit(
    monkeypatch: pytest.MonkeyPatch, media_service: MediaService, admin: User
) -> None:
    monkeypatch.setattr(settings, 'media_max_bytes', 5 * 1024 * 1024)

    with pytest.raises(BadRequestError) as exc_info:
        await media_service.upload(admin, b'x' * (5 * 1024 * 1024 + 1))

    assert exc_info.value.message == TOO_LARGE_ERROR_MESSAGE.format(size='5 MB')


# --- ENSURE_EXISTS ------------------------------------------------------------------------------------------


async def test_ensure_exists_accepts_an_existing_image(media_service: MediaService, admin: User) -> None:
    media = await media_service.upload(admin, PNG)

    await media_service.ensure_exists(media.id)


async def test_ensure_exists_accepts_no_image(media_service: MediaService) -> None:
    await media_service.ensure_exists(None)


async def test_ensure_exists_rejects_a_missing_image(media_service: MediaService) -> None:
    missing = uuid.uuid4()

    with pytest.raises(expected_exception=BadRequestError) as exc_info:
        await media_service.ensure_exists(media_id=missing)

    assert exc_info.value.message == MISSING_REFERENCE_ERROR_MESSAGE.format(media_id=missing)


async def test_ensure_exists_rejects_an_inactive_image(
    media_service: MediaService,
    admin: User,
    crud: FakeMediaCRUD,
) -> None:
    media = await media_service.upload(admin, PNG)
    crud.items[media.id].is_active = False

    with pytest.raises(expected_exception=BadRequestError) as exc_info:
        await media_service.ensure_exists(media_id=media.id)

    assert exc_info.value.message == MISSING_REFERENCE_ERROR_MESSAGE.format(media_id=media.id)
