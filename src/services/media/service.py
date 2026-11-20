"""Business rules for media."""

import asyncio
import uuid
from pathlib import Path

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.constants import MEDIA_ALLOWED_FORMATS, MEDIA_JPEG_QUALITY
from core.settings import settings
from crud.media import media_crud
from exceptions.base import BadRequestError, NotFoundError, UnprocessableError
from models.media import Media
from models.user import User
from schemas.media import MediaCreate
from utils.common import format_size
from utils.images import ImageError, ImageSaveError, convert_to_jpeg

from .storage import MediaStorage, MediaStorageError

# Error messages
EMPTY_FILE_ERROR_MESSAGE = 'The uploaded file is empty'
TOO_LARGE_ERROR_MESSAGE = 'The uploaded file is too large: the maximum allowed size is {size}'
SAVE_ERROR_MESSAGE = 'The image could not be saved'
NOT_FOUND_ERROR_MESSAGE = 'Image not found'
MISSING_REFERENCE_ERROR_MESSAGE = 'The image {media_id} does not exist'

# Log messages
FORBIDDEN_LOG_MESSAGE = 'Image upload forbidden for role {role}'
INVALID_LOG_MESSAGE = 'Invalid image - upload was rejected: {exc}'
FAILED_LOG_MESSAGE = 'Image upload failed: {exc}'
MISSING_REFERENCE_LOG_MESSAGE = 'Reference to a missing image: {media_id}'
MISSING_FILE_LOG_MESSAGE = 'The record of image {media_id} exists but its file is missing on the disk'


class MediaService:
    """Upload and retrieval of images."""

    def __init__(self, session: AsyncSession, storage: MediaStorage | None = None) -> None:
        self._session: AsyncSession = session
        self._crud = media_crud
        self._storage: MediaStorage = storage or MediaStorage(settings.media_dir)

    async def upload(self, user: User, data: bytes) -> Media:
        """Validate an uploaded image, convert it to JPEG and store it."""
        if not data:
            raise BadRequestError(EMPTY_FILE_ERROR_MESSAGE)
        if len(data) > settings.media_max_bytes:
            raise BadRequestError(TOO_LARGE_ERROR_MESSAGE.format(size=format_size(settings.media_max_bytes)))

        try:
            jpeg = await asyncio.to_thread(
                convert_to_jpeg,
                data,
                allowed_formats=MEDIA_ALLOWED_FORMATS,
                max_pixels=settings.media_max_pixels,
                quality=MEDIA_JPEG_QUALITY,
            )
        except ImageError as exc:
            logger.warning(INVALID_LOG_MESSAGE, exc=exc)
            raise BadRequestError(str(exc)) from exc
        except ImageSaveError as exc:
            logger.error(FAILED_LOG_MESSAGE, exc=exc)
            raise UnprocessableError(SAVE_ERROR_MESSAGE) from exc

        media: Media | None = None
        committed = False
        try:
            media = await self._crud.create(MediaCreate(size=len(jpeg), uploaded_by=user.id), self._session)
            await self._storage.save(media.id, jpeg)
            await self._session.commit()
            committed = True
        except (SQLAlchemyError, MediaStorageError) as exc:
            await self._session.rollback()
            logger.exception(FAILED_LOG_MESSAGE, exc=exc)
            raise UnprocessableError(SAVE_ERROR_MESSAGE) from exc
        finally:
            if not committed and media is not None:
                # Delete the file if commit failed
                await self._storage.discard(media.id)

        return media

    async def get_image_path(self, media_id: uuid.UUID) -> Path:
        """Return the path of the JPEG file of an image."""
        if not await self._crud.exists(media_id, self._session):
            raise NotFoundError(NOT_FOUND_ERROR_MESSAGE)
        if not await self._storage.exists(media_id):
            logger.error(MISSING_FILE_LOG_MESSAGE, media_id=media_id)
            raise NotFoundError(NOT_FOUND_ERROR_MESSAGE)
        return self._storage.path_for(media_id)

    async def ensure_exists(self, media_id: uuid.UUID | None) -> None:
        """Check that an image exists."""
        if media_id is None:
            return
        if not await self._crud.exists(media_id, self._session) or not await self._storage.exists(media_id):
            logger.warning(MISSING_REFERENCE_LOG_MESSAGE, media_id=media_id)
            raise BadRequestError(MISSING_REFERENCE_ERROR_MESSAGE.format(media_id=media_id))
