# Deploy - Malandula Django site (SQLite)

**Designed by VictoryLAB**

## What this supports
- **One login for customers and admins:** `/account/login/`
  - Admin/staff users are redirected to `/admin/` after login (and can open Admin from the nav/profile).
  - Normal customers go to `/account/`.

## Database
- This project now uses **SQLite** (`db.sqlite3`) for both local and production.
- No `DATABASE_URL` or PostgreSQL configuration is required.
- Important: on Render's free filesystem, `db.sqlite3` is **ephemeral** and can be lost on redeploy/restart. For permanent production data, use a persistent disk or external database.

## Render setup
1. Push this project to GitHub.
2. On Render, create a **Web Service** from the repo. Runtime comes from `runtime.txt` (`python-3.13.5`).
3. Set the commands:
   - **Build Command**
     ```
     python -m pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput
     ```
     (`bash build.sh` does the same if you prefer using the included script.)
   - **Start Command**
     ```
     python manage.py collectstatic --noinput && python manage.py migrate --noinput && gunicorn victory.wsgi:application --bind 0.0.0.0:${PORT:-8000} --log-file -
     ```
4. Set environment variables in Render (no quotes around values):
   - `SECRET_KEY` = a long random secret
   - `DEBUG` = `False`
   - `ALLOWED_HOSTS` = `your-app-name.onrender.com` (optional on Render: `RENDER_EXTERNAL_HOSTNAME` is added automatically)
   - `CSRF_TRUSTED_ORIGINS` = `https://your-app-name.onrender.com` (optional on Render: derived automatically)
   - `SITE_URL` = `https://your-app-name.onrender.com` (optional on Render: derived automatically)
   - Optional: `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`
   - Optional diagnostics (read-only): `DIAGNOSTICS_TOKEN` = a random token. With it set, `GET /__diagnostics/?token=YOUR_TOKEN` returns DB/static health and the last logged exception traceback (secrets redacted). Leave it unset to disable the endpoint.
   - Optional email: `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, `EMAIL_NOTIFICATIONS_ENABLED` (leave the last one unset to keep email notices off)
5. Deploy, then create an admin user using Render's Shell:
   ```
   python manage.py createsuperuser
   ```
6. Open `/account/login/` and sign in (same page for admin and customers).

## Static files and security
- WhiteNoise middleware is enabled and `STATIC_ROOT` is `staticfiles/`. `collectstatic` in the build/start command is required.
- `SECURE_PROXY_SSL_HEADER` is set for Render's TLS proxy. With `DEBUG=False`, secure session/CSRF cookies are enabled and HTTPS redirect is on by default on Render.
- Uploaded media is on the local filesystem and is also ephemeral on Render unless you configure persistent/object storage.

## Local checks
```powershell
.\daud\Scripts\python.exe manage.py check
.\daud\Scripts\python.exe manage.py test --verbosity 0
```

## Database diagnostics
```powershell
python manage.py db_diagnostics
```
