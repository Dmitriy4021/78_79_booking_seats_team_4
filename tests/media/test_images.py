"""Tests for ``utils.images.convert_to_jpeg`` (pure Pillow, no database, no anything)."""

import io
from collections.abc import Collection
from typing import Any, TypedDict

import pytest
from PIL import Image

from core.constants import MEDIA_ALLOWED_FORMATS
from tests.media.helpers import JPEG_MAGIC, describe, make_image_bytes, make_noise_png
from utils.images import (
    ImageTooManyPixelsError,
    InvalidImageError,
    UnsupportedImageFormatError,
    convert_to_jpeg,
)


class OptionsTypedDict(TypedDict):
    allowed_formats: Collection[str]
    max_pixels: int
    quality: int


DEFAULT_TEST_OPTIONS: OptionsTypedDict = {
    'allowed_formats': MEDIA_ALLOWED_FORMATS,
    'max_pixels': 25_000_000,
    'quality': 85,
}


def convert(data: bytes, **overrides: Any) -> bytes:
    return convert_to_jpeg(data, **{**DEFAULT_TEST_OPTIONS, **overrides})


@pytest.mark.parametrize(
    argnames='fmt,mode',
    argvalues=[
        ('PNG', 'RGB'),
        ('PNG', 'RGBA'),
        ('PNG', 'L'),
        ('PNG', 'LA'),
        ('PNG', 'P'),
        ('JPEG', 'RGB'),
        ('JPEG', 'L'),
        ('JPEG', 'CMYK'),
    ],
)
def test_png_and_jpeg_become_rgb_jpeg(fmt: str, mode: str) -> None:
    result = convert(make_image_bytes(fmt, size=(50, 40), mode=mode))

    assert result.startswith(JPEG_MAGIC)
    assert describe(result) == ('JPEG', 'RGB', (50, 40))


def test_transparent_png_gets_a_white_background() -> None:
    result = convert(make_image_bytes('PNG', size=(10, 10), mode='RGBA', color=(0, 0, 0, 0)))

    with Image.open(io.BytesIO(result)) as image:
        pixel = image.getpixel((5, 5))
    assert isinstance(pixel, tuple)
    red, green, blue = pixel
    assert min(red, green, blue) >= 250


def test_palette_png_with_transparency_gets_a_white_background() -> None:
    result = convert(make_image_bytes('PNG', size=(10, 10), mode='P', color=0, transparency=0))

    with Image.open(io.BytesIO(result)) as image:
        pixel = image.getpixel((5, 5))
    assert isinstance(pixel, tuple)
    red, green, blue = pixel
    assert min(red, green, blue) >= 250


def test_higher_quality_gives_bigger_file() -> None:
    source = make_noise_png()

    assert len(convert(source, quality=95)) > len(convert(source, quality=10))


@pytest.mark.parametrize(
    argnames='fmt',
    argvalues=['GIF', 'WEBP', 'BMP'],
)
def test_other_image_formats_are_rejected(fmt: str) -> None:
    with pytest.raises(UnsupportedImageFormatError):
        convert(make_image_bytes(fmt, size=(8, 8)))


def test_format_is_taken_from_content_not_from_name() -> None:
    gif_bytes = make_image_bytes('GIF', size=(8, 8))

    with pytest.raises(UnsupportedImageFormatError):
        convert(gif_bytes)


@pytest.mark.parametrize(
    argnames='data',
    argvalues=[b'', b'definitely not an image', b'\x89PNG\r\n\x1a\n'],
)
def test_non_images_are_rejected(data: bytes) -> None:
    with pytest.raises(expected_exception=InvalidImageError):
        convert(data)


def test_truncated_image_is_rejected() -> None:
    with pytest.raises(expected_exception=InvalidImageError):
        convert(make_noise_png()[:600])


def test_image_over_pixel_limit_is_rejected() -> None:
    with pytest.raises(expected_exception=ImageTooManyPixelsError):
        convert(make_image_bytes('PNG', size=(100, 100)), max_pixels=5000)


def test_image_exactly_at_pixel_limit_is_accepted() -> None:
    result = convert(make_image_bytes('PNG', size=(100, 50)), max_pixels=5000)

    assert describe(result)[2] == (100, 50)


def test_decompression_bomb_is_rejected() -> None:
    source = make_image_bytes('PNG', size=(20000, 10000), mode='1', color=0)
    with pytest.raises(expected_exception=ImageTooManyPixelsError):
        convert(source)
