# Deploy (free) - Malandula Django site

## What this supports
- **One login for customers and admins:** `/account/login/`
  - Admin/staff users are redirected to `/admin/` after login (and can open Admin from the nav/profile).
  - Normal customers go to `/account/`.
- **Postgres in production** via `DATABASE_URL` (SQLite remains default for local dev).

## Important notes
- Use Postgres for a real internet deployment (persistent DB).
- Free hosts may have **ephemeral disk** for uploaded media (`media/`). Product/gallery uploads can be lost on redeploy unless you use persistent storage/object storage.
- Do not deploy with `DEBUG=True`.

## Free deployment option (recommended): Render + Postgres
1. Push this project to GitHub.
2. Create a Postgres database (Render Postgres / Neon / Supabase) and copy its connection URL (`DATABASE_URL`).
3. On Render, create a **Web Service** from the repo.
4. Configure:
   - **Build Command**
     `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
   - **Start Command**
     `gunicorn victory.wsgi --log-file -`
5. Set environment variables:
   - `SECRET_KEY` = long random secret
   - `DEBUG` = `False`
   - `DATABASE_URL` = your Postgres URL (e.g. `postgres://USER:PASSWORD@HOST:5432/DBNAME`)
   - `ALLOWED_HOSTS` = `your-app-name.onrender.com`
   - `CSRF_TRUSTED_ORIGINS` = `https://your-app-name.onrender.com`
   - `SITE_URL` = `https://your-app-name.onrender.com`
6. Deploy, then create an admin user in the host shell:
   - `python manage.py createsuperuser`
7. Open `/account/login/` and sign in (same page for admin and customers).

## Local checks
```powershell
.\daud\Scripts\python.exe manage.py check
.\daud\Scripts\python.exe manage.py test --verbosity 0
```

## Production-style local check
```powershell
$env:DEBUG='False'
$env:ALLOWED_HOSTS='localhost,127.0.0.1'
.\daud\Scripts\python.exe manage.py collectstatic --noinput
.\daud\Scripts\python.exe manage.py check
```

## Notes
- If `DATABASE_URL` is not set, the app uses local SQLite (`db.sqlite3`).
- For Postgres URLs without `sslmode`, the app defaults to SSL when `DEBUG=False` (override with `DB_SSLMODE` if needed).
