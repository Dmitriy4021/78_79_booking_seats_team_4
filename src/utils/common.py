"""Common helpers."""

import datetime as dt

BYTES_IN_KB = 1024
BYTES_IN_MB = 1024 * 1024


def utcnow() -> dt.datetime:
    """Return the current date and time in UTC.

    Returns
    -------
    dt.datetime
        A timezone-aware datetime (``dt.UTC`` timezone).
    """
    return dt.datetime.now(tz=dt.UTC)


def format_size(num_bytes: int) -> str:
    """Format a size in bytes as a human-readable string.

    Parameters
    ----------
    num_bytes
        The size in bytes.

    Returns
    -------
    str
        The size with a unit: ``bytes`` below 1 KB, ``KB`` below 1 MB and ``MB`` above.

    Examples
    --------
    >>> format_size(5 * 1024 * 1024)
    '5 MB'
    >>> format_size(1536)
    '1.5 KB'
    >>> format_size(1000)
    '1000 bytes'
    >>> format_size(1_500_000)
    '1.4 MB'
    """
    if num_bytes >= BYTES_IN_MB:
        value, unit = num_bytes / BYTES_IN_MB, 'MB'
    elif num_bytes >= BYTES_IN_KB:
        value, unit = num_bytes / BYTES_IN_KB, 'KB'
    else:
        return f'{num_bytes} bytes'
    return f'{round(value, 1):g} {unit}'
