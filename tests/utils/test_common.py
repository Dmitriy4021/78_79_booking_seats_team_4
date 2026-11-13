"""Tests for the small helpers in ``utils``."""

import pytest

from utils.common import format_size


@pytest.mark.parametrize(
    argnames='num_bytes,expected',
    argvalues=[
        (0, '0 bytes'),
        (1000, '1000 bytes'),
        (1024, '1 KB'),
        (1536, '1.5 KB'),
        (1024 * 1024, '1 MB'),
        (5 * 1024 * 1024, '5 MB'),
        (int(2.5 * 1024 * 1024), '2.5 MB'),
    ],
)
def test_format_size(num_bytes: int, expected: str) -> None:
    assert format_size(num_bytes) == expected
