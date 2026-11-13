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
    """Return an RGB version of an image, ready to be saved as JPEG.

    Transparent images are flattened onto a white background.

    Parameters
    ----------
    image
        The decoded image, in any mode.

    Returns
    -------
    PIL.Image.Image
        An ``RGB`` image.
    """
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

    Parameters
    ----------
    data
        Raw bytes of an upload.
    allowed_formats
        Pillow format names that are accepted, e.g. ``{'JPEG', 'PNG'}``.
    max_pixels
        Maximum ``width * height``. Just another size limit.
    quality
        JPEG quality, 1-95.

    Returns
    -------
    bytes
        The JPEG file.

    Raises
    ------
    InvalidImageError
        The data is not a decodable image.
    UnsupportedImageFormatError
        The image format is not in ``allowed_formats``.
    ImageTooManyPixelsError
        The image has more than ``max_pixels`` pixels.
    ImageSaveError
        Re-encoding failed: a valid image could not be converted to JPEG.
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
