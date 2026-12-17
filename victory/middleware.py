"""Server-side exception logging for production diagnosis.

Nothing here is rendered to site visitors. Exceptions are logged with a full
traceback to stderr (captured by Render) and kept in memory so a token-gated
diagnostics endpoint can return the exact last failure without exposing it
publicly.
"""

import logging
import threading
import time
import traceback

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import Http404

logger = logging.getLogger('victory.errors')

_lock = threading.Lock()
_last_error = {}


def _redact(text):
    """Remove known secret values from diagnostic text."""
    text = str(text)
    for name in (
        'SECRET_KEY',
        'DATABASE_URL',
        'DIAGNOSTICS_TOKEN',
        'EMAIL_HOST_PASSWORD',
    ):
        value = getattr(settings, name, '') or ''
        if value:
            text = text.replace(value, '***')
    # DATABASE_URL is parsed into components; redact the password separately.
    password = settings.DATABASES.get('default', {}).get('PASSWORD', '')
    if password:
        text = text.replace(password, '***')
    mail_password = (
        settings.MAILERS.get('default', {})
        .get('OPTIONS', {})
        .get('password', '')
    )
    if mail_password:
        text = text.replace(mail_password, '***')
    return text


class ExceptionLoggingMiddleware:
    """Log unhandled exceptions with a full traceback, then re-raise."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        # Expected control-flow exceptions are not failures.
        if isinstance(exception, (Http404, PermissionDenied)):
            return None

        formatted = ''.join(
            traceback.format_exception(
                type(exception), exception, exception.__traceback__
            )
        )
        safe_traceback = _redact(formatted)
        logger.error(
            'Unhandled exception on %s %s\n%s',
            request.method,
            request.path,
            safe_traceback,
        )

        with _lock:
            _last_error.clear()
            _last_error.update({
                'time': time.time(),
                'method': request.method,
                'path': request.path,
                'type': type(exception).__name__,
                'message': _redact(str(exception)),
                'traceback': safe_traceback,
            })
        # Returning None lets Django's normal error handling continue.
        return None


def get_last_error():
    """Return a copy of the most recent logged exception (for diagnostics)."""
    with _lock:
        return dict(_last_error)
