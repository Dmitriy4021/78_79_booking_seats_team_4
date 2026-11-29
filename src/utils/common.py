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
    """Format a size using base-1024 units.

    Use bytes below 1 KB, KB below 1 MB, and MB from 1 MB onward.
    Round KB and MB values to one decimal place and omit trailing zeros.
    """
    if num_bytes >= BYTES_IN_MB:
        value, unit = num_bytes / BYTES_IN_MB, 'MB'
    elif num_bytes >= BYTES_IN_KB:
        value, unit = num_bytes / BYTES_IN_KB, 'KB'
    else:
        return f'{num_bytes} bytes'
    return f'{round(value, 1):g} {unit}'
