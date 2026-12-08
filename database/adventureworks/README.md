# AdventureWorks para PostgreSQL

Contiene el artefacto que se restaura automáticamente al crear el volumen de la base:
`adventureworks.dump` (formato `pg_dump -Fc`, 18.4 MB, 112 MB restaurado en 68 tablas).

- Origen del esquema y los datos: port a PostgreSQL de AdventureWorks 2014 de Lorin Thwaits,
  instantánea [`morenoh149/postgresDBSamples`](https://github.com/morenoh149/postgresDBSamples)
  en el commit `2bdc9539762092912655e1b82b7433d3151389dc`.
- Los datos son los mismos del `.bak` oficial de Microsoft «Adventure Works 2014 OLTP Script»;
  el port los convierte a CSV + `install.sql`.
- El diccionario reducido está en `docs/database/diccionario_datos.md` y las consultas de
  referencia en `database/scripts/referencia/`.

## Cómo se carga

`compose.yaml` monta esta carpeta en `/adventureworks` (sólo lectura) y
`database/scripts/init/01_adventureworks.sh` ejecuta `pg_restore` la primera vez que se crea el
volumen `db_data`. `database/scripts/init/02_aw_reader.sh` crea después el usuario `aw_reader`
de sólo lectura.

**Los scripts de inicialización sólo se ejecutan con el volumen vacío.** Para recargar desde
cero:

```bash
docker compose down -v
docker compose up -d db
```

> En Docker Desktop para Windows, `down -v` a veces informa que eliminó el volumen pero conserva
> los datos. Si tras el reinicio faltan `aw_reader` o las tablas, vacía el volumen a mano:
> `docker run --rm -v spaoi_db_data:/d alpine sh -c "rm -rf /d/*"` y vuelve a `docker compose up -d db`.

## Cómo se regeneró el dump

Se hizo una sola vez y el resultado se versionó; no es necesario repetirlo para trabajar. Sólo
si se cambia de versión de AdventureWorks:

```bash
# 1. Descargar el port fijado al commit
curl -L https://codeload.github.com/morenoh149/postgresDBSamples/tar.gz/2bdc9539762092912655e1b82b7433d3151389dc -o aw.tar.gz
tar -xzf aw.tar.gz -C database/adventureworks/build --strip-components=2 "*postgresDBSamples-*/adventureworks"

# 2. Cargar en una base temporal (psql debe correr con el directorio actual en build/)
docker compose exec -T db psql -U app_user -d postgres -c "CREATE DATABASE adventureworks_raw;"
docker run --rm -w /build -v "$PWD/database/adventureworks/build:/build" \
  -e PGPASSWORD=change_me --network spaoi_default postgres:16-alpine \
  psql -h db -U app_user -d adventureworks_raw -f install.sql

# 3. Quitar los esquemas de conveniencia del port (pe, hr, pr, pu, sa) y volcar
docker compose exec -T db psql -U app_user -d adventureworks_raw -c "DROP SCHEMA pe, hr, pr, pu, sa CASCADE;"
docker run --rm -w /build -v "$PWD/database/adventureworks/build:/build" \
  -e PGPASSWORD=change_me --network spaoi_default postgres:16-alpine \
  pg_dump -h db -U app_user -d adventureworks_raw --no-owner --no-acl -Fc -f adventureworks.dump
```

La carpeta `build/` está ignorada por Git; sólo se versiona `adventureworks.dump`.

## Verificación de integridad

```bash
docker compose exec -T db psql -U app_user -d inventory -c "
SELECT (SELECT count(*) FROM pg_tables
        WHERE schemaname IN ('person','humanresources','production','purchasing','sales')) AS tablas,
       (SELECT count(*) FROM sales.salesorderheader) AS pedidos,
       (SELECT count(*) FROM sales.salesorderdetail) AS lineas,
       (SELECT count(*) FROM production.product) AS productos;"
```

Valores esperados: `tablas = 68`, `pedidos = 31465`, `lineas = 121317`, `productos = 504`.
