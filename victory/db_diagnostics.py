"""Credential-safe database connectivity diagnostics.

Only the hostname and port are ever exposed. Passwords, usernames, the full
DATABASE_URL and query-string credentials are never returned or logged.
"""

import os
import socket
from urllib.parse import urlparse

from django.conf import settings
from django.db import DEFAULT_DB_ALIAS, connections

DNS_TIMEOUT = 2.0
SOCKET_TIMEOUT = 5.0


def _clean(value):
    return str(value or '').strip().strip('"').strip("'").strip()


def _safe_port(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _redact(text):
    """Remove known secret values from any error text."""
    text = str(text)
    secrets = []
    for name in ('SECRET_KEY', 'DATABASE_URL', 'DIAGNOSTICS_TOKEN'):
        value = getattr(settings, name, '') or ''
        if value:
            secrets.append(value)
    password = settings.DATABASES.get('default', {}).get('PASSWORD', '')
    if password:
        secrets.append(password)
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


def _hostname_port(database_url, db_config):
    """Return only the hostname and port from a URL (or Django config)."""
    raw = _clean(database_url)
    if raw:
        parsed = urlparse(raw)
        if parsed.scheme.lower() in {'postgres', 'postgresql'}:
            return parsed.hostname or '', _safe_port(parsed.port)
    return db_config.get('HOST', '') or '', _safe_port(db_config.get('PORT'))


def collect_database_diagnostics(
    alias=DEFAULT_DB_ALIAS,
    database_url=None,
    db_config=None,
    check_connection=True,
):
    """Run real DNS, TCP and Django connection checks without leaking secrets."""
    raw_url = _clean(
        os.environ.get('DATABASE_URL', '') if database_url is None else database_url
    )
    config = (
        settings.DATABASES.get(alias, {}) if db_config is None else db_config
    )

    host, port = _hostname_port(raw_url, config)
    effective_port = port or 5432

    result = {
        'DATABASE_URL_PRESENT': bool(raw_url),
        'DATABASE_ENGINE': config.get('ENGINE', ''),
        'SQLITE_FALLBACK_ACTIVE': bool(
            getattr(settings, 'IS_SQLITE_FALLBACK', False)
        ),
        'SQLITE_FALLBACK_REASON': getattr(
            settings, 'SQLITE_FALLBACK_REASON', ''
        ),
        'DATABASE_HOST_PRESENT': bool(host),
        'DATABASE_HOST': host,
        'DATABASE_PORT': str(port or ''),
        'DATABASE_DNS_RESOLVED': False,
        'DATABASE_PORT_REACHABLE': False,
        'DATABASE_CONNECTION_SUCCESSFUL': False,
        'IS_RENDER': bool(getattr(settings, 'IS_RENDER', False)),
    }

    if host:
        try:
            socket.getaddrinfo(host, effective_port, type=socket.SOCK_STREAM)
            result['DATABASE_DNS_RESOLVED'] = True
        except Exception as exc:
            result['DATABASE_DNS_ERROR_TYPE'] = type(exc).__name__
            result['DATABASE_DNS_ERROR'] = _redact(str(exc))

        if result['DATABASE_DNS_RESOLVED']:
            try:
                with socket.create_connection(
                    (host, effective_port), timeout=SOCKET_TIMEOUT
                ):
                    result['DATABASE_PORT_REACHABLE'] = True
            except Exception as exc:
                result['DATABASE_PORT_ERROR_TYPE'] = type(exc).__name__
                result['DATABASE_PORT_ERROR'] = _redact(str(exc))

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

    if (
        result['IS_RENDER']
        and not result['DATABASE_DNS_RESOLVED']
        and host
        and ('.' not in host or host.endswith('.render.com'))
    ):
        result['RENDER_NETWORK_HINT'] = (
            'An internal Render database hostname resolves only from a service '
            'in the same Render region. Use the External Database URL, or move '
            'the web service into the database region.'
        )

    return result
