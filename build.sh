#!/usr/bin/env bash

set -o errexit
set -o pipefail

python -m pip install -r requirements.txt

# collectstatic builds the WhiteNoise manifest; migrate builds the SQLite schema.
python manage.py collectstatic --no-input
python manage.py migrate --noinput
