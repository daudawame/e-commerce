web: python manage.py collectstatic --noinput && python manage.py migrate --noinput && gunicorn victory.wsgi:application --bind 0.0.0.0:${PORT:-8000} --log-file -
