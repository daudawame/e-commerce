"""Credential-safe database connectivity diagnostics."""

from django.conf import settings
from django.db import DEFAULT_DB_ALIAS, connections


def _redact(text):
    """Remove known secret values from any error text."""
    text = str(text)
    secrets = []
    for name in ('SECRET_KEY', 'DATABASE_URL', 'DIAGNOSTICS_TOKEN'):
        value = getattr(settings, name, '') or ''
        if value:
            secrets.append(value)
    mail_password = (
        settings.MAILERS.get('default', {})
        .get('OPTIONS', {})
        .get('password', '')
    )
    if mail_password:
        secrets.append(mail_password)
    for value in secrets:
        text = text.replace(value, '***')
    return text


def collect_database_diagnostics(alias=DEFAULT_DB_ALIAS, check_connection=True):
    """Run a real Django connection check for the configured database."""
    config = settings.DATABASES.get(alias, {})
    result = {
        'DATABASE_ENGINE': config.get('ENGINE', ''),
        'DATABASE_NAME': str(config.get('NAME', '')),
        'DATABASE_CONNECTION_SUCCESSFUL': False,
        'IS_RENDER': bool(getattr(settings, 'IS_RENDER', False)),
    }

    if check_connection:
        connection = connections[alias]
        try:
            connection.ensure_connection()
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                cursor.fetchone()
            result['DATABASE_CONNECTION_SUCCESSFUL'] = True
        except Exception as exc:
            result['DATABASE_CONNECTION_ERROR_TYPE'] = type(exc).__name__
            result['DATABASE_CONNECTION_ERROR'] = _redact(str(exc))
        finally:
            connection.close()

    return result
