"""Tests for ``MediaService`` (business rules), with a fake CRUD and a mocked session."""

import uuid
from unittest.mock import AsyncMock

import pytest

from core.settings import settings
from exceptions.base import BadRequestError, ForbiddenError, NotFoundError, UnprocessableError
from models.user import User
from services.media import (
    EMPTY_FILE_ERROR_MESSAGE,
    FORBIDDEN_ERROR_MESSAGE,
    MISSING_REFERENCE_ERROR_MESSAGE,
    NOT_FOUND_ERROR_MESSAGE,
    SAVE_ERROR_MESSAGE,
    TOO_LARGE_ERROR_MESSAGE,
    MediaService,
)
from tests.media.fakes import FakeMediaCRUD
from tests.media.helpers import JPEG_MAGIC, describe, make_image_bytes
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
    session: AsyncMock,
) -> None:
    user: User = request.getfixturevalue(user_fixture)

    media = await media_service.upload(user, PNG)

    stored = crud.items[media.id]
    assert stored.uploaded_by == user.id
    assert stored.data.startswith(JPEG_MAGIC)  # PNG was converted to JPEG.
    assert describe(stored.data) == ('JPEG', 'RGB', (30, 20))
    assert stored.size == len(stored.data)
    session.commit.assert_awaited_once()


# --- UPLOAD: REJECTION --------------------------------------------------------------------------------------


async def test_regular_user_cannot_upload(
    media_service: MediaService, regular_user: User, crud: FakeMediaCRUD, session: AsyncMock
) -> None:
    with pytest.raises(ForbiddenError) as exc_info:
        await media_service.upload(regular_user, PNG)

    assert exc_info.value.message == FORBIDDEN_ERROR_MESSAGE
    assert not crud.items
    session.commit.assert_not_awaited()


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
    assert too_large.value.message == TOO_LARGE_ERROR_MESSAGE.format('100 bytes')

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
    data: bytes, media_service: MediaService, admin: User, crud: FakeMediaCRUD, session: AsyncMock
) -> None:
    with pytest.raises(BadRequestError) as exc_info:
        await media_service.upload(admin, data)

    assert_rejected_for_content(exc_info)
    assert not crud.items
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
    media_service: MediaService, admin: User, crud: FakeMediaCRUD, session: AsyncMock
) -> None:
    crud.fail_on_create = True

    with pytest.raises(UnprocessableError) as exc_info:
        await media_service.upload(admin, PNG)

    assert exc_info.value.message == SAVE_ERROR_MESSAGE
    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()


async def test_conversion_failure_is_a_save_error(
    monkeypatch: pytest.MonkeyPatch, media_service: MediaService, admin: User, crud: FakeMediaCRUD
) -> None:
    def broken(*_args: object, **_kwargs: object) -> bytes:
        raise ImageSaveError('simulated')

    monkeypatch.setattr('services.media.convert_to_jpeg', broken)

    with pytest.raises(UnprocessableError) as exc_info:
        await media_service.upload(admin, PNG)

    assert exc_info.value.message == SAVE_ERROR_MESSAGE
    assert not crud.items


# --- GET_IMAGE ----------------------------------------------------------------------------------------------


async def test_get_image_returns_stored_bytes(media_service: MediaService, admin: User) -> None:
    media = await media_service.upload(admin, PNG)

    data = await media_service.get_image(media.id)

    assert data.startswith(JPEG_MAGIC)


async def test_get_image_unknown_id(media_service: MediaService) -> None:
    with pytest.raises(NotFoundError) as exc_info:
        await media_service.get_image(uuid.uuid4())

    assert exc_info.value.message == NOT_FOUND_ERROR_MESSAGE


async def test_get_image_inactive_is_not_found(
    media_service: MediaService, admin: User, crud: FakeMediaCRUD
) -> None:
    media = await media_service.upload(admin, PNG)
    crud.items[media.id].is_active = False

    with pytest.raises(NotFoundError) as exc_info:
        await media_service.get_image(media.id)

    assert exc_info.value.message == NOT_FOUND_ERROR_MESSAGE


async def test_too_large_message_names_the_limit(
    monkeypatch: pytest.MonkeyPatch, media_service: MediaService, admin: User
) -> None:
    monkeypatch.setattr(settings, 'media_max_bytes', 5 * 1024 * 1024)

    with pytest.raises(BadRequestError) as exc_info:
        await media_service.upload(admin, b'x' * (5 * 1024 * 1024 + 1))

    assert exc_info.value.message == TOO_LARGE_ERROR_MESSAGE.format('5 MB')


# --- ENSURE_EXISTS ------------------------------------------------------------------------------------------


async def test_ensure_exists_accepts_an_existing_image(media_service: MediaService, admin: User) -> None:
    media = await media_service.upload(admin, PNG)

    await media_service.ensure_exists(media.id)  # Does not raise.


async def test_ensure_exists_accepts_no_image(media_service: MediaService) -> None:
    await media_service.ensure_exists(None)  # None is valid.


async def test_ensure_exists_rejects_a_missing_image(media_service: MediaService) -> None:
    missing = uuid.uuid4()

    with pytest.raises(BadRequestError) as exc_info:
        await media_service.ensure_exists(missing)

    assert exc_info.value.message == MISSING_REFERENCE_ERROR_MESSAGE.format(missing)


async def test_ensure_exists_rejects_an_inactive_image(
    media_service: MediaService, admin: User, crud: FakeMediaCRUD
) -> None:
    media = await media_service.upload(admin, PNG)
    crud.items[media.id].is_active = False

    with pytest.raises(BadRequestError) as exc_info:
        await media_service.ensure_exists(media.id)

    assert exc_info.value.message == MISSING_REFERENCE_ERROR_MESSAGE.format(media.id)
