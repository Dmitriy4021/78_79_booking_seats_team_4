"""Business rules for media.

Everything that is *decided* about images lives here:
* who may upload
* which files are acceptable;
* what happens to a file before it is stored.
"""

import asyncio
import uuid

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.constants import MEDIA_ALLOWED_FORMATS, MEDIA_JPEG_QUALITY
from core.settings import settings
from crud.media import media_crud
from exceptions.base import BadRequestError, ForbiddenError, NotFoundError, UnprocessableError
from models.media import Media
from models.user import User, UserRole
from schemas.media import MediaCreate
from utils.common import format_size
from utils.images import ImageError, ImageSaveError, convert_to_jpeg

MEDIA_UPLOAD_ROLES = frozenset({
    UserRole.ADMIN,
    UserRole.MANAGER,
})

# Error messages
FORBIDDEN_ERROR_MESSAGE = 'Only administrators and managers can upload images'
EMPTY_FILE_ERROR_MESSAGE = 'The uploaded file is empty'
TOO_LARGE_ERROR_MESSAGE = 'The uploaded file is too large: the maximum allowed size is {}'
SAVE_ERROR_MESSAGE = 'The image could not be saved'
NOT_FOUND_ERROR_MESSAGE = 'Image not found'
MISSING_REFERENCE_ERROR_MESSAGE = 'The image {} does not exist'

# Log messages
FORBIDDEN_LOG_MESSAGE = 'Image upload forbidden for role {}'
INVALID_LOG_MESSAGE = 'Invalid image - upload was rejected: {}'
FAILED_LOG_MESSAGE = 'Image upload failed: {}'
MISSING_REFERENCE_LOG_MESSAGE = 'Reference to a missing image: {}'
SUCCESS_LOG_MESSAGE = 'Created record in table "media": id={}, size={} bytes, uploaded_by={}'


class MediaService:
    """Upload and retrieval of images.

    Parameters
    ----------
    session
        The database session to work in. This service commits it when it stores an image.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session: AsyncSession = session
        self._crud = media_crud

    async def upload(self, user: User, data: bytes) -> Media:
        """Validate an uploaded image, convert it to JPEG and store it.

        Parameters
        ----------
        user
            The authenticated user who is uploading the image.
            Must be an administrator or a manager.
        data
            Raw bytes of the uploaded file.

        Returns
        -------
        Media
            The stored (and committed) image record. Its ``data`` is the converted JPEG.

        Raises
        ------
        ForbiddenError
            The user's role is not allowed to upload images.
        BadRequestError
            The file is not acceptable:

            * ``data`` is empty;
            * ``data`` is larger than ``settings.media_max_bytes`;
            * it is not a valid JPEG or PNG image, or it has too many pixels.
        UnprocessableError
            A valid image could not be converted to JPEG, or the database failed to store it.

        Notes
        -----
        **Permissions:** only administrators and managers may upload.
        """
        if user.role not in MEDIA_UPLOAD_ROLES:
            logger.warning(FORBIDDEN_LOG_MESSAGE, user.role)
            raise ForbiddenError(FORBIDDEN_ERROR_MESSAGE)

        if not data:
            raise BadRequestError(EMPTY_FILE_ERROR_MESSAGE)
        if len(data) > settings.media_max_bytes:
            raise BadRequestError(TOO_LARGE_ERROR_MESSAGE.format(format_size(settings.media_max_bytes)))

        try:
            # Pillow is CPU-bound and blocking hence ``to_thread``.
            jpeg = await asyncio.to_thread(
                convert_to_jpeg,
                data,
                allowed_formats=MEDIA_ALLOWED_FORMATS,
                max_pixels=settings.media_max_pixels,
                quality=MEDIA_JPEG_QUALITY,
            )
        except ImageError as exc:
            logger.warning(INVALID_LOG_MESSAGE, exc)
            raise BadRequestError(str(exc)) from exc
        except ImageSaveError as exc:
            logger.error(FAILED_LOG_MESSAGE, exc)
            raise UnprocessableError(SAVE_ERROR_MESSAGE) from exc

        try:
            media = await self._crud.create(MediaCreate(data=jpeg, uploaded_by=user.id), self._session)
            await self._session.commit()
        except SQLAlchemyError as exc:
            await self._session.rollback()
            logger.exception(FAILED_LOG_MESSAGE, exc)
            raise UnprocessableError(SAVE_ERROR_MESSAGE) from exc

        logger.info(SUCCESS_LOG_MESSAGE, media.id, media.size, user.id)
        return media

    async def get_image(self, media_id: uuid.UUID) -> bytes:
        """Return the JPEG bytes of an image.

        Parameters
        ----------
        media_id
            ID of the image, as returned by ``upload``.

        Returns
        -------
        bytes
            The JPEG file.

        Raises
        ------
        NotFoundError
            There is no active image with this ID. An inactive image is treated exactly like one which
            does not exist.

        Notes
        -----
        No permissions are required.
        """
        data = await self._crud.get_data(media_id, self._session)
        if data is None:
            raise NotFoundError(NOT_FOUND_ERROR_MESSAGE)
        return data

    async def ensure_exists(self, media_id: uuid.UUID | None) -> None:
        """Check that an image exists.

        Parameters
        ----------
        media_id
            The ID of the image which is going to be referenced, or ``None`` if the resource has
            no photo (nothing is checked then).

        Raises
        ------
        BadRequestError
            ``media_id`` is given, but there is no active image with this ID.
        """
        if media_id is not None and not await self._crud.exists(media_id, self._session):
            logger.warning(MISSING_REFERENCE_LOG_MESSAGE, media_id)
            raise BadRequestError(MISSING_REFERENCE_ERROR_MESSAGE.format(media_id))
