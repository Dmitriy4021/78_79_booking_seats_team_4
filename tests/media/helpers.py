"""Helpers for building test images."""

import io
from pathlib import Path
from typing import Any

from PIL import Image

from services.media.storage import MediaStorage

JPEG_MAGIC = b'\xff\xd8\xff'


def make_image_bytes(
    fmt: str = 'PNG',
    size: tuple[int, int] = (40, 30),
    mode: str = 'RGB',
    color: float | tuple[float, ...] | str = 'red',
    **save_kwargs: Any,
) -> bytes:
    """Return an encoded image of the given format, size and mode."""
    buffer = io.BytesIO()
    Image.new(mode, size, color).save(buffer, format=fmt, **save_kwargs)
    return buffer.getvalue()


def make_noise_png(size: tuple[int, int] = (300, 300)) -> bytes:
    """Return a noise PNG."""
    buffer = io.BytesIO()
    Image.effect_noise(size, 80).convert('RGB').save(buffer, format='PNG')
    return buffer.getvalue()


def describe(data: bytes) -> tuple[str | None, str, tuple[int, int]]:
    """Return ``(format, mode, size)`` of encoded image bytes."""
    with Image.open(io.BytesIO(data)) as image:
        return image.format, image.mode, image.size


def stored_files(storage: MediaStorage) -> list[Path]:
    """Return everything in the storage directory."""
    return sorted(storage.directory.glob(pattern='*')) if storage.directory.is_dir() else []
