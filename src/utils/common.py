import datetime as dt


def utcnow() -> dt.datetime:
    """Return the current UTC date and time."""
    return dt.datetime.now(tz=dt.UTC)
