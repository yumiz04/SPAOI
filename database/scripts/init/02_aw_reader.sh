#!/bin/bash
# Crea el usuario de solo lectura aw_reader sobre los esquemas de AdventureWorks.
# Se ejecuta después de 01_adventureworks.sh, en la creación inicial del volumen.
set -euo pipefail

AW_USER="${AW_DB_USER:-aw_reader}"
AW_PASSWORD="${AW_DB_PASSWORD:-change_me}"

psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     --set ON_ERROR_STOP=1 \
     --set aw_user="$AW_USER" \
     --set aw_password="$AW_PASSWORD" <<'EOSQL'
-- Rol de login con contraseña tomada del entorno; no se guarda en el dump.
SELECT format('CREATE ROLE %I LOGIN', :'aw_user')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'aw_user') \gexec
ALTER ROLE :"aw_user" WITH LOGIN PASSWORD :'aw_password';

-- Permisos de base de datos: solo conectar.
SELECT format('REVOKE ALL ON DATABASE %I FROM %I', current_database(), :'aw_user') \gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'aw_user') \gexec

-- Lectura de los cinco esquemas originales de AdventureWorks.
GRANT USAGE ON SCHEMA person, humanresources, production, purchasing, sales TO :"aw_user";
GRANT SELECT ON ALL TABLES IN SCHEMA person, humanresources, production, purchasing, sales TO :"aw_user";

-- Defensa adicional: cualquier transacción del rol es de solo lectura.
ALTER ROLE :"aw_user" SET default_transaction_read_only = on;
EOSQL

echo "Usuario $AW_USER creado con acceso de solo lectura a AdventureWorks."
