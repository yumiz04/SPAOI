#!/bin/bash
# Ejecuta las once consultas de referencia contra la base de datos.
# Uso dentro del contenedor:
#   docker compose exec -T db bash /referencia/ejecutar_todos.sh -U aw_reader -d inventory
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"

for archivo in "$DIR"/[0-9][0-9]_*.sql; do
    echo "=============================================================="
    echo "== $(basename "$archivo")"
    echo "=============================================================="
    psql -v ON_ERROR_STOP=1 "$@" -f "$archivo"
    echo
done
