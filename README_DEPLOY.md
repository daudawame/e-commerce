# Deploy - Malandula Django site (Render + PostgreSQL)

**Designed by VictoryLAB**

## What this supports
- **One login for customers and admins:** `/account/login/`
  - Admin/staff users are redirected to `/admin/` after login (and can open Admin from the nav/profile).
  - Normal customers go to `/account/`.
- **PostgreSQL in production** via `DATABASE_URL`. SQLite is used only for local development when `DATABASE_URL` is unset and `DEBUG=True`.
- There is no silent SQLite fallback on Render: a missing or blank `DATABASE_URL` produces a clear configuration error at startup.

## Database configuration (`victory/settings.py`)
- Accepts both `postgres://USER:PASSWORD@HOST:5432/DBNAME` and `postgresql://...`.
- Credentials are read only from `DATABASE_URL`; none are committed to the repository.
- `sslmode` from the URL is respected. When it is absent, production defaults to `sslmode=require` (override with `DB_SSLMODE`, or set it to an empty value to disable).
- Connection pooling uses `DB_CONN_MAX_AGE` (default `60` seconds).
- The driver is `psycopg[binary]==3.2.10` from `requirements.txt`, which Django 6.1 supports through `django.db.backends.postgresql`.
- `SECRET_KEY` must be supplied in production; only local development generates a temporary one.

## Deploy to Render
1. Push this project to GitHub.
2. Create a PostgreSQL database on Render (or use Neon/Supabase) and copy its connection URL.
3. On Render, create a **Web Service** from the repo. Runtime comes from `runtime.txt` (`python-3.13.5`).
4. Set the commands:
   - **Build Command**
     ```
     python -m pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput
     ```
     (`bash build.sh` does the same if you prefer using the included script.)
   - **Start Command**
     ```
     python manage.py collectstatic --noinput && python manage.py migrate --noinput && gunicorn victory.wsgi:application --bind 0.0.0.0:${PORT:-8000} --log-file -
     ```
     Running `collectstatic`/`migrate` at startup guarantees the runtime uses the same files and database as the deployed process. If your Build Command already ran both successfully, this is harmless and fast. `${PORT:-8000}` is expanded by Render's shell and also works locally in bash.
5. Set environment variables in Render (no quotes around values):
   - `SECRET_KEY` = a long random secret (for example, output of `python -c "import secrets; print(secrets.token_urlsafe(50))"`)
   - `DEBUG` = `False`
   - `DATABASE_URL` = the Postgres URL, e.g. `postgres://USER:PASSWORD@HOST:5432/DBNAME` (Render's **Internal Database URL** is best)
   - `ALLOWED_HOSTS` = `your-app-name.onrender.com` (optional on Render: `RENDER_EXTERNAL_HOSTNAME` is added automatically)
   - `CSRF_TRUSTED_ORIGINS` = `https://your-app-name.onrender.com` (optional on Render: derived automatically)
   - `SITE_URL` = `https://your-app-name.onrender.com` (optional on Render: derived automatically)
   - Optional: `DB_SSLMODE`, `DB_CONN_MAX_AGE` (default `60`), `DB_CONNECT_TIMEOUT` (default `10` seconds), `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`
   - Optional diagnostics (read-only): `DIAGNOSTICS_TOKEN` = a random token. With it set, `GET /__diagnostics/?token=YOUR_TOKEN` returns DB/static health and the last logged exception traceback (secrets redacted). Leave it unset to disable the endpoint.
   - Optional email: `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, `EMAIL_NOTIFICATIONS_ENABLED` (leave the last one unset to keep email notices off)
6. Deploy, then create an admin user using Render's Shell:
   ```
   python manage.py createsuperuser
   ```
7. Open `/account/login/` and sign in (same page for admin and customers).

## Database connectivity diagnostics
Run this in Render Shell (or locally) to check DNS, TCP and a real Django
connection without printing credentials:

```powershell
python manage.py db_diagnostics
```

It reports only hostname/port and results such as:

```text
DATABASE_URL_PRESENT: true
DATABASE_HOST_PRESENT: true
DATABASE_DNS_RESOLVED: false
DATABASE_PORT_REACHABLE: false
DATABASE_CONNECTION_SUCCESSFUL: false
```

If DNS resolution fails with an internal Render database hostname, the web
service and PostgreSQL database must be in the same Render region. Either move
the service into that region or use the database's **External Database URL**.
Never substitute `localhost` or a hardcoded IP. The same diagnostic data is
available (with `DIAGNOSTICS_TOKEN` set) at `/__diagnostics/`.

`sslmode` from `DATABASE_URL` wins. Otherwise public Render database hosts
(`*postgres.render.com`) use `require`, while private internal service names use
`prefer`; override with `DB_SSLMODE` if needed.

### Emergency SQLite fallback (opt-in only)

PostgreSQL remains the production database. If DNS resolution for the
`DATABASE_URL` host fails, you can explicitly allow an emergency fallback:

```text
ALLOW_SQLITE_FALLBACK = true
```

Optional:

```text
SQLITE_FALLBACK_PATH = /path/to/emergency.sqlite3
```

When active, Django logs a loud warning and uses a **brand-new empty SQLite
database** stored on Render's ephemeral disk. Existing orders, customers and
products are **not** migrated into it, and the file can disappear on redeploy or
restart. This is only a temporary way to keep pages rendering while you fix
`DATABASE_URL`; remove `ALLOW_SQLITE_FALLBACK` as soon as PostgreSQL resolves.

`python manage.py db_diagnostics` reports:

```text
SQLITE_FALLBACK_ACTIVE: True
SQLITE_FALLBACK_REASON: database_host_did_not_resolve
```

## Static files and security
- WhiteNoise middleware is enabled and `STATIC_ROOT` is `staticfiles/`. `collectstatic` in the build command is required by `CompressedManifestStaticFilesStorage`.
- `SECURE_PROXY_SSL_HEADER` is set for Render's TLS proxy. With `DEBUG=False`, secure session/CSRF cookies are enabled, HTTPS redirect is on by default on Render, and HSTS is opt-in via `SECURE_HSTS_SECONDS`.
- Uploaded media is on the local filesystem. Free hosts have ephemeral disks, so product/gallery uploads can be lost on redeploy unless you configure persistent/object storage.

## Local checks
```powershell
.\daud\Scripts\python.exe manage.py check
.\daud\Scripts\python.exe manage.py test --verbosity 0
```
`DEBUG=True` with no `DATABASE_URL` selects local `db.sqlite3`. Optionally set `SECRET_KEY` locally for stable sessions.

## Production-style local check (SQLite must fail)
This should print the clear `DATABASE_URL is required in production` error:
```powershell
$env:RENDER='true'
$env:DEBUG='False'
$env:SECRET_KEY='local-test-only-not-for-deployment'
.\daud\Scripts\python.exe manage.py check
```
To check a real PostgreSQL configuration locally, set `DATABASE_URL` to a reachable database and run `manage.py check`, `manage.py migrate --plan` and `manage.py migrate --noinput`.

## Notes
- If `DATABASE_URL` is missing in production, startup stops with `ImproperlyConfigured` and an instruction to set it. It never falls back to SQLite there.
- If `DATABASE_URL` is set to a non-Postgres scheme, the error names the scheme and the accepted `postgres://` / `postgresql://` formats.
