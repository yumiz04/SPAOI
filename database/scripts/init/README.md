# Scripts de inicialización de PostgreSQL

Este directorio se monta en `/docker-entrypoint-initdb.d` del servicio `db` de
`compose.yaml`. La imagen oficial de PostgreSQL ejecuta los archivos **solo cuando el
volumen `db_data` está vacío**, en orden alfabético:

- `00_extensions.sql`: habilita pgvector (`CREATE EXTENSION vector`).
- `01_adventureworks.sh`: restaura `database/adventureworks/adventureworks.dump` (68 tablas de
  los esquemas `person`, `humanresources`, `production`, `purchasing` y `sales`).
- `02_aw_reader.sh`: crea el rol `aw_reader` con contraseña de `AW_DB_PASSWORD`, le da `USAGE`
  y `SELECT` sobre los cinco esquemas y fuerza `default_transaction_read_only = on`.

El esquema `app`, donde viven las tablas propias del sistema, **no** se crea aquí: lo crea
la migración `core.0001_crear_esquema_app` al ejecutar `migrate`, de modo que también exista
en la base de pruebas. Ver `docs/database/extension_app.md`.

Para volver a ejecutar los scripts hay que borrar los datos:

```bash
docker compose down -v
docker compose up -d db
```

Si el volumen parece no borrarse en Docker Desktop (los datos siguen ahí), vacíalo a mano:

```bash
docker run --rm -v spaoi_db_data:/d alpine sh -c "rm -rf /d/*"
```

No incluir credenciales reales en estos archivos: se versionan. Los valores por defecto de
desarrollo (`change_me`) se toman de `.env` y no son válidos para producción.
