"""Sending e-mails over SMTP."""

import smtplib
import ssl
from collections.abc import Sequence
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from core.constants import SMTP_TIMEOUT
from core.settings import settings
from services.notifications.templates import RenderedEmail

PERMANENT_SMTP_CODE = 500


def is_permanent_failure(error: Exception) -> bool:
    """Tell whether retrying a failed delivery is pointless (bad credentials, a 5xx refusal)."""
    if isinstance(error, smtplib.SMTPAuthenticationError | smtplib.SMTPNotSupportedError):
        return True
    if isinstance(error, smtplib.SMTPRecipientsRefused):
        return all(code >= PERMANENT_SMTP_CODE for code, _ in error.recipients.values())
    return isinstance(error, smtplib.SMTPResponseException) and error.smtp_code >= PERMANENT_SMTP_CODE


def build_message(recipients: Sequence[str], email: RenderedEmail) -> EmailMessage:
    """Build the MIME message: a plain-text body with an HTML alternative."""
    sender = settings.smtp_sender
    message = EmailMessage()
    message['From'] = sender
    message['To'] = ', '.join(recipients)
    message['Subject'] = email.subject
    message['Date'] = formatdate(localtime=False)
    message['Message-ID'] = make_msgid(domain=sender.rpartition('@')[2].rstrip('>') or None)
    message.set_content(email.text_body)
    message.add_alternative(email.html_body, subtype='html')
    return message


def send_email(recipients: Sequence[str], email: RenderedEmail) -> None:
    """Send one message over a fresh SMTP connection.

    ``smtplib`` / network errors are passed on: the Celery task decides whether to retry
    (see ``is_permanent_failure``).
    """
    message = build_message(recipients, email)

    connection: smtplib.SMTP
    if settings.smtp_security == 'ssl':
        connection = smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            timeout=SMTP_TIMEOUT,
            context=ssl.create_default_context(),
        )
    else:
        connection = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=SMTP_TIMEOUT)

    with connection as smtp:
        if settings.smtp_security == 'starttls':
            smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password.get_secret_value())
        smtp.send_message(message)
