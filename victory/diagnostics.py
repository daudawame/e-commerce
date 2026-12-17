"""Token-gated production diagnostics (no secrets in responses)."""

import os
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.http import Http404, JsonResponse
from django.views.decorators.cache import never_cache

from .db_diagnostics import collect_database_diagnostics
from .middleware import get_last_error


def _redact(text):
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


@never_cache
def diagnostics(request):
    """Return database/static health and the last logged exception.

    Requires DIAGNOSTICS_TOKEN in the environment and the matching value in
    the ``token`` query parameter or ``X-Diagnostics-Token`` header.
    """
    token = getattr(settings, 'DIAGNOSTICS_TOKEN', '')
    supplied = (
        request.headers.get('X-Diagnostics-Token')
        or request.GET.get('token', '')
        or ''
    )
    if not token or supplied != token:
        raise Http404

    data = {
        'debug': settings.DEBUG,
        'is_render': getattr(settings, 'IS_RENDER', False),
        'sqlite_fallback_active': bool(
            getattr(settings, 'IS_SQLITE_FALLBACK', False)
        ),
        'sqlite_fallback_reason': getattr(settings, 'SQLITE_FALLBACK_REASON', ''),
        'database': {},
        'static': {},
        'last_error': get_last_error(),
    }

    db = data['database']
    db['engine'] = settings.DATABASES['default']['ENGINE']
    db['host_configured'] = bool(settings.DATABASES['default'].get('HOST'))
    db['name_configured'] = bool(settings.DATABASES['default'].get('NAME'))
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        db['connection_ok'] = True
    except Exception as exc:
        db['connection_ok'] = False
        db['error_type'] = type(exc).__name__
        db['error'] = _redact(str(exc))

    try:
        tables = set(connection.introspection.table_names())
        expected = (
            'django_migrations',
            'store_product',
            'store_category',
            'store_businessinfo',
            'store_order',
            'store_deliveryarea',
        )
        db['tables'] = {name: name in tables for name in expected}
        if 'django_migrations' in tables:
            with connection.cursor() as cursor:
                cursor.execute('SELECT COUNT(*) FROM django_migrations')
                db['applied_migration_count'] = cursor.fetchone()[0]
    except Exception as exc:
        db['table_check_error'] = type(exc).__name__
        db['table_check_message'] = _redact(str(exc))

    static_root = Path(settings.STATIC_ROOT)
    static = data['static']
    static['root'] = str(static_root)
    static['root_exists'] = static_root.is_dir()
    static['manifest_exists'] = (static_root / 'staticfiles.json').is_file()
    static['css_exists'] = (static_root / 'css' / 'style.css').is_file()
    static['hero_exists'] = (static_root / 'images' / 'hero.jpg').is_file()
    static['whitenoise_middleware'] = (
        'whitenoise.middleware.WhiteNoiseMiddleware' in settings.MIDDLEWARE
    )

    # Safe, real DNS/port/connection facts. Credentials are never included.
    data['database_diagnostics'] = collect_database_diagnostics()

    response = JsonResponse(data)
    response['Cache-Control'] = 'no-store'
    return response
