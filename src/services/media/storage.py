"""Storing the files of uploaded images on the disk."""

import asyncio
import os
import uuid
from pathlib import Path

from loguru import logger

MEDIA_FILE_SUFFIX = '.jpg'

WRITE_FAILED_LOG_MESSAGE = 'Could not write the file of image {media_id}: {exc}'
DISCARD_FAILED_LOG_MESSAGE = 'Could not remove the file of image {media_id}: {exc}'
FILE_STORED_LOG_MESSAGE = 'Stored the file of image {media_id} ({size} bytes)'


class MediaStorageError(Exception):
    """The file of an image could not be written."""


class MediaStorage:
    """Files of images in one directory."""

    def __init__(self, directory: Path) -> None:
        self.directory: Path = directory

    def path_for(self, media_id: uuid.UUID) -> Path:
        """Return the path of the file of an image (the file may not exist)."""
        return self.directory / f'{media_id}{MEDIA_FILE_SUFFIX}'

    async def exists(self, media_id: uuid.UUID) -> bool:
        """Tell whether the file of an image exists."""
        return await asyncio.to_thread(self.path_for(media_id).is_file)

    async def save(self, media_id: uuid.UUID, data: bytes) -> None:
        """Write the file of an image."""
        try:
            await asyncio.to_thread(self._write, self.path_for(media_id), data)
        except OSError as exc:
            logger.error(WRITE_FAILED_LOG_MESSAGE, media_id=media_id, exc=exc)
            raise MediaStorageError(str(object=exc)) from exc
        logger.info(FILE_STORED_LOG_MESSAGE, media_id=media_id, size=len(data))

    async def discard(self, media_id: uuid.UUID) -> None:
        """Remove the file of an image, if there is one."""
        try:
            await asyncio.to_thread(self.path_for(media_id).unlink, missing_ok=True)
        except OSError as exc:
            logger.warning(DISCARD_FAILED_LOG_MESSAGE, media_id=media_id, exc=exc)

    def _write(self, path: Path, data: bytes) -> None:
        """Write ``data`` to ``path``."""
        self.directory.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_name(f'.{path.name}.tmp')
        try:
            with temp_path.open(mode='wb') as file:
                file.write(data)
                file.flush()
                os.fsync(fd=file.fileno())
            temp_path.replace(target=path)
        except OSError:
            temp_path.unlink(missing_ok=True)
            raise
