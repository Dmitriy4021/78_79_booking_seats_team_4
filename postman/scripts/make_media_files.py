"""Create the files that the media Postman collection uploads.

Run from the repository root: ``uv run python postman/scripts/make_media_files.py``.
"""

import io
import os
from pathlib import Path

from PIL import Image

FILES_DIR = Path(__file__).parent.parent / 'media_files'


def encode(image: Image.Image, fmt: str, **kwargs: object) -> bytes:
    """Return the image encoded in the given format."""
    buffer = io.BytesIO()
    image.save(buffer, format=fmt, **kwargs)
    return buffer.getvalue()


def main() -> None:
    """Write all the media files for the testing."""
    FILES_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        'photo.png': encode(Image.new('RGBA', (40, 30), (255, 0, 0, 128)), 'PNG'),
        'photo.jpg': encode(Image.new('RGB', (40, 30), 'blue'), 'JPEG'),
        'animation.gif': encode(Image.new('RGB', (8, 8), 'green'), 'GIF'),
        'not_an_image.png': b'This is plain text with a .png name.\n',
        'empty.png': b'',
        'too_large.png': os.urandom(6 * 1024 * 1024),
    }
    for name, data in files.items():
        (FILES_DIR / name).write_bytes(data)
        print(f'{name}: {len(data)} bytes')


if __name__ == '__main__':
    main()
