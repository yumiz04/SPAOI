#!/bin/sh
# Prepara la base y arranca el proceso indicado en CMD.
# `migrate` y `setup_roles` son idempotentes y seguros en cada arranque.
set -eu

python manage.py migrate --noinput
python manage.py setup_roles

exec "$@"
