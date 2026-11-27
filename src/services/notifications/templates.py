"""Texts of the e-mails: a plain-text and an HTML version of every message."""

import datetime as dt
import html
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from string import Template
from typing import TYPE_CHECKING

from core.constants import BOOKING_TIMEZONE, ENCODING
from core.enums import BookingNotificationEvent

if TYPE_CHECKING:
    from models.booking import Booking, BookingTableSlot

__all__ = [
    'RenderedEmail',
    'booking_start',
    'format_date',
    'format_time_range',
    'render_auto_cancellation',
    'render_cafe_cancellation',
    'render_reminder',
    'render_staff_notification',
    'render_user_deactivation',
]

EMAIL_TEMPLATES_DIR = Path(__file__).parent / 'email_templates'
LAYOUT_TEMPLATE = 'booking_email.html'
ROW_TEMPLATE = 'booking_email_row.html'

MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')

STAFF_HEADINGS = {
    BookingNotificationEvent.CREATED: 'New booking',
    BookingNotificationEvent.UPDATED: 'Booking changed',
    BookingNotificationEvent.CANCELED: 'Booking canceled',
}
STAFF_SUBJECT = '[{cafe}] {heading} #{booking_id}: {date}, {time}'
STAFF_INTRO = '{heading} in "{cafe}".'
STAFF_OUTRO = 'You receive this message because you manage this cafe.'
FIELD_TITLES = {
    'booking_date': 'date',
    'tables_slots': 'tables and time',
    'guest_number': 'number of guests',
    'note': 'note',
    'status': 'status',
    'is_active': 'activity',
}

REMINDER_SUBJECT = 'Reminder: your booking at "{cafe}" on {date} at {time}'
REMINDER_HEADING = 'Your booking is coming up'
REMINDER_INTRO = 'Hello, {guest}! This is a reminder about your booking at "{cafe}".'
REMINDER_OUTRO = 'You can still change or cancel the booking before it starts. See you soon!'

CAFE_CANCELLATION_HEADING = 'Your booking has been canceled'
CAFE_CANCELLATION_INTRO = (
    'Your booking at "{cafe}" has been canceled because the cafe is currently unavailable.'
)

AUTO_CANCELLATION_INTRO = (
    'Your booking at "{cafe}" has been canceled because your arrival was not confirmed '
    'within {minutes} minutes of the start time.'
)
AUTO_CANCELLATION_OUTRO = 'If you were at the cafe, please contact its staff.'

USER_DEACTIVATED_HEADING = 'Your account has been deactivated'
USER_DEACTIVATION_INTRO = 'As a result, your upcoming bookings have been canceled. Total canceled: {count}.'
USER_DEACTIVATION_OUTRO = 'We apologize for any inconvenience caused.'

NO_SLOTS_ERROR = 'Booking {} has no active tables and time slots.'

LABEL_BOOKING = 'Booking'
LABEL_STATUS = 'Status'
LABEL_CAFE = 'Cafe'
LABEL_DATE = 'Date'
LABEL_TABLES = 'Tables and time'
LABEL_GUESTS = 'Guests'
LABEL_NOTE = 'Note'
LABEL_GUEST = 'Guest'
LABEL_CHANGED = 'Changed'
LABEL_MADE_BY = 'Made by'
LABEL_PHONE = 'Phone of the cafe'

Rows = list[tuple[str, str]]


@dataclass(frozen=True, slots=True)
class RenderedEmail:
    """The content of an e-mail without a recipient."""

    subject: str
    text_body: str
    html_body: str


def booking_start(booking: 'Booking') -> dt.datetime | None:
    """Get the start of the first active time slot (timezone-aware), ``None`` if there are no slots."""
    if not booking.tables_slots:
        return None
    first_start = min(link.slot.start_time for link in booking.tables_slots)
    return dt.datetime.combine(booking.booking_date, first_start, tzinfo=BOOKING_TIMEZONE)


def format_date(date: dt.date) -> str:
    """Format a date unambiguously (``7 Nov 2026``)."""
    return f'{date.day} {MONTHS[date.month - 1]} {date.year}'


def format_time_range(start: dt.time, end: dt.time) -> str:
    """Format a time interval (``18:00-19:30``)."""
    return f'{start:%H:%M}-{end:%H:%M}'


def _single_line(text: str) -> str:
    """Collapse all whitespace (including line breaks) into single spaces (e-mail memes)."""
    return ' '.join(text.split())


def _html_value(value: str) -> str:
    """Escape value for HTML."""
    return '<br>'.join(html.escape(line) for line in value.split('\n'))


def _start_time(booking: 'Booking') -> str:
    """``HH:MM`` of the booking start; a booking without slots cannot be described."""
    start = booking_start(booking)
    if start is None:
        raise ValueError(NO_SLOTS_ERROR.format(booking.id))
    return f'{start:%H:%M}'


def _table_line(link: 'BookingTableSlot') -> str:
    """One booked table for one time slot."""
    time_range = format_time_range(link.slot.start_time, link.slot.end_time)
    return f'Table #{link.table_id} ({link.table.seat_number} seats): {time_range}'


def _table_lines(booking: 'Booking') -> str:
    """List the booked tables and times, one per line."""
    links = sorted(booking.tables_slots, key=lambda link: (link.slot.start_time, link.table_id))
    return '\n'.join(_table_line(link) for link in links)


def _booking_rows(booking: 'Booking') -> Rows:
    """Rows that describe the booking itself (shared by all messages)."""
    rows: Rows = [
        (LABEL_BOOKING, f'#{booking.id}'),
        (LABEL_CAFE, f'{booking.cafe.name}, {booking.cafe.address}'),
        (LABEL_DATE, format_date(booking.booking_date)),
        (LABEL_TABLES, _table_lines(booking)),
        (LABEL_GUESTS, str(booking.guest_number)),
    ]
    if booking.note:
        rows.append((LABEL_NOTE, booking.note))
    return rows


def _guest_description(booking: 'Booking') -> str:
    """Name and contacts of the booking owner."""
    user = booking.user
    contacts = ', '.join(contact for contact in (user.email, user.phone) if contact)
    return f'{user.username} ({contacts})' if contacts else user.username


@cache
def _load_template(name: str) -> Template:
    """Read an HTML template from ``email_templates/`` (once; the result is cached)."""
    return Template(template=(EMAIL_TEMPLATES_DIR / name).read_text(encoding=ENCODING))


def _compose(heading: str, intro: str, rows: Rows, outro: str) -> tuple[str, str]:
    """Build the plain-text and the HTML bodies from the same content."""
    text_parts = [heading, '', intro, '']
    for label, value in rows:
        first, *rest = value.split('\n')
        text_parts.append(f'{label}: {first}')
        text_parts.extend(f'{" " * (len(label) + 2)}{line}' for line in rest)
    text_parts.extend(['', outro])

    row_template = _load_template(ROW_TEMPLATE)
    html_rows = '\n'.join(
        row_template.substitute(label=html.escape(label), value=_html_value(value)).rstrip()
        for label, value in rows
    )
    html_body = _load_template(LAYOUT_TEMPLATE).substitute(
        heading=html.escape(heading),
        intro=html.escape(intro),
        rows=html_rows,
        outro=html.escape(outro),
    )
    return '\n'.join(text_parts) + '\n', html_body


def render_staff_notification(
    booking: 'Booking',
    event: BookingNotificationEvent,
    *,
    changed_fields: Sequence[str] = (),
    actor_name: str | None = None,
) -> RenderedEmail:
    """Render the message that tells the managers about a booking event."""
    heading = STAFF_HEADINGS[event]
    start_time = _start_time(booking)
    rows = _booking_rows(booking)
    rows.insert(1, (LABEL_STATUS, str(booking.status)))
    rows.append((LABEL_GUEST, _guest_description(booking)))
    if event == BookingNotificationEvent.UPDATED and changed_fields:
        titles = ', '.join(FIELD_TITLES.get(field, field) for field in changed_fields)
        rows.append((LABEL_CHANGED, titles))
    if actor_name:
        rows.append((LABEL_MADE_BY, actor_name))

    text_body, html_body = _compose(
        heading=heading,
        intro=STAFF_INTRO.format(heading=heading, cafe=booking.cafe.name),
        rows=rows,
        outro=STAFF_OUTRO,
    )
    subject = STAFF_SUBJECT.format(
        cafe=booking.cafe.name,
        heading=heading,
        booking_id=booking.id,
        date=format_date(booking.booking_date),
        time=start_time,
    )
    return RenderedEmail(subject=_single_line(subject), text_body=text_body, html_body=html_body)


def render_cafe_cancellation(booking: 'Booking') -> RenderedEmail:
    """Tell the booking owner why the booking was canceled."""
    text_body, html_body = _compose(
        heading=CAFE_CANCELLATION_HEADING,
        intro=CAFE_CANCELLATION_INTRO.format(cafe=booking.cafe.name),
        rows=_booking_rows(booking),
        outro='',
    )
    return RenderedEmail(subject=CAFE_CANCELLATION_HEADING, text_body=text_body, html_body=html_body)


def render_auto_cancellation(booking: 'Booking', late_minutes: int) -> RenderedEmail:
    """Tell the booking owner that the booking was canceled because their arrival wasn't confirmed."""
    text_body, html_body = _compose(
        heading=CAFE_CANCELLATION_HEADING,
        intro=AUTO_CANCELLATION_INTRO.format(cafe=booking.cafe.name, minutes=late_minutes),
        rows=_booking_rows(booking),
        outro=AUTO_CANCELLATION_OUTRO,
    )
    return RenderedEmail(subject=CAFE_CANCELLATION_HEADING, text_body=text_body, html_body=html_body)


def render_user_deactivation(canceled_count: int) -> RenderedEmail:
    """Confirm account deactivation and report any canceled bookings."""
    text_body, html_body = _compose(
        heading=USER_DEACTIVATED_HEADING,
        intro=USER_DEACTIVATION_INTRO.format(count=canceled_count),
        rows=[],
        outro=USER_DEACTIVATION_OUTRO,
    )
    return RenderedEmail(subject=USER_DEACTIVATED_HEADING, text_body=text_body, html_body=html_body)


def render_reminder(booking: 'Booking') -> RenderedEmail:
    """Render the reminder that is sent to the owner of a booking."""
    start_time = _start_time(booking)
    rows = _booking_rows(booking)
    rows.append((LABEL_PHONE, booking.cafe.phone))
    text_body, html_body = _compose(
        heading=REMINDER_HEADING,
        intro=REMINDER_INTRO.format(guest=booking.user.username, cafe=booking.cafe.name),
        rows=rows,
        outro=REMINDER_OUTRO,
    )
    subject = REMINDER_SUBJECT.format(
        cafe=booking.cafe.name,
        date=format_date(booking.booking_date),
        time=start_time,
    )
    return RenderedEmail(subject=_single_line(subject), text_body=text_body, html_body=html_body)
