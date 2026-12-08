#!/bin/bash
# Restaura AdventureWorks (esquemas person, humanresources, production,
# purchasing, sales) en la base POSTGRES_DB la primera vez que se crea el
# volumen. El dump se generó con pg_dump -Fc --no-owner --no-acl a partir del
# port a PostgreSQL de AdventureWorks 2014 (ver database/adventureworks/README.md).
set -euo pipefail

DUMP=/adventureworks/adventureworks.dump

if [ ! -f "$DUMP" ]; then
    echo "ERROR: no se encontró $DUMP. Revisa el montaje de database/adventureworks en compose.yaml." >&2
    exit 1
fi

echo "Restaurando AdventureWorks desde $DUMP"
pg_restore \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_DB" \
    --no-owner \
    --no-acl \
    --exit-on-error \
    "$DUMP"

echo "AdventureWorks restaurada."
