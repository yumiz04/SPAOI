# Scripts de inicialización de PostgreSQL

Este directorio se monta en `/docker-entrypoint-initdb.d` del servicio `db` de
`compose.yaml`. La imagen oficial de PostgreSQL ejecuta los archivos **solo cuando el
volumen `db_data` está vacío**, en orden alfabético.

- `00_extensions.sql`: habilita pgvector (`CREATE EXTENSION vector`).
- H04 añadirá aquí la importación de AdventureWorks y el usuario `aw_reader` de solo lectura.

Para volver a ejecutar los scripts hay que borrar los datos:

```bash
docker compose down -v
docker compose up -d db
```

No incluir credenciales reales en estos archivos: se versionan.
