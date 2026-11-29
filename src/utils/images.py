"""Image processing helpers.

Pure Pillow code.
"""

import io
from collections.abc import Collection

from PIL import Image, ImageOps, UnidentifiedImageError

WHITE = (255, 255, 255)  # The background for transparent pixels.


class ImageError(Exception):
    """Bad data: not an acceptable image for whatever reason.

    The base class of the errors which are caused by the uploaded data.
    """


class InvalidImageError(ImageError):
    """The data cannot be decoded as an image."""


class UnsupportedImageFormatError(ImageError):
    """The image is valid, but its format is not allowed."""


class ImageTooManyPixelsError(ImageError):
    """The image has more pixels than allowed."""


class ImageSaveError(Exception):
    """The image is valid, but it could not be converted to JPEG.

    Not an ``ImageError``: the data is fine, so this is a server-side failure.
    """


def _flatten_to_rgb(image: Image.Image) -> Image.Image:
    """Return an RGB image with transparency flattened onto a white background."""
    if image.has_transparency_data:
        rgba = image.convert(mode='RGBA')
        background = Image.new('RGB', rgba.size, color=WHITE)
        background.paste(rgba, mask=rgba.getchannel(channel='A'))
        return background

    if image.mode != 'RGB':
        return image.convert('RGB')

    return image


def convert_to_jpeg(
    data: bytes,
    *,
    allowed_formats: Collection[str],
    max_pixels: int,
    quality: int,
) -> bytes:
    """Validate an uploaded image and re-encode it as JPEG.

    Reject undecodable data with ``InvalidImageError``.
    Raise ``UnsupportedImageFormatError`` for formats outside ``allowed_formats``.
    Raise ``ImageTooManyPixelsError`` if the image exceeds ``max_pixels`` pixels.
    Raise ``ImageSaveError`` if JPEG encoding fails.
    """
    try:
        with Image.open(fp=io.BytesIO(initial_bytes=data)) as image:
            if image.format not in allowed_formats:
                raise UnsupportedImageFormatError(
                    f'Unsupported image format: {image.format}. Allowed: {", ".join(sorted(allowed_formats))}'
                )
            width, height = image.size
            if width * height > max_pixels:
                raise ImageTooManyPixelsError(f'The image has too many pixels: {width}x{height} pixels')
            image.load()
            prepared = _flatten_to_rgb(ImageOps.exif_transpose(image))
    except ImageError:
        raise
    except Image.DecompressionBombError as exc:
        raise ImageTooManyPixelsError('The image has too many pixels') from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImageError('The file is not a valid image') from exc

    try:
        output = io.BytesIO()
        prepared.save(fp=output, format='JPEG', quality=quality, optimize=True)
    except (OSError, ValueError) as exc:
        raise ImageSaveError('Could not convert the image to JPEG') from exc
    return output.getvalue()
