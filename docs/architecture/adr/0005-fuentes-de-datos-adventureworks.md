# ADR 0005 — Fuentes de datos separadas y solo lectura

- **Estado:** aceptado
- **Fecha:** 2026-12-08
- **Decisores:** Equipo Astro (Amado, Iván, Estefanía)
- **Historia:** H05 — Modelos de lectura de AdventureWorks y tablas de extensión

## Contexto

AdventureWorks y las tablas propias de SPAOI viven en la misma base PostgreSQL
(`inventory`). AdventureWorks es la fuente operativa y no se puede modificar; las
extensiones (lotes, alertas, riesgo, pronósticos) se administran con migraciones de Django.
Se necesita una separación que impida escrituras accidentales en la fuente y que deje las
tablas originales fuera de las migraciones.

## Decisión

1. **Dos alias de base de datos:** `default` usa `app_user` (escribe en el esquema `app`
   y en las tablas de Django) y `aw` usa `aw_reader` con
   `default_transaction_read_only = on`.
2. **Router `AdventureWorksRouter`:** los modelos de `catalog`, `inventory`, `sales`,
   `purchasing` y `suppliers` se leen y escriben por el alias `aw`; `allow_migrate`
   devuelve `False` para esas apps y para el alias `aw` en todos los casos.
3. **Modelos `managed = False`** con `db_table` calificado (`"production"."product"`):
   nunca se crean, alteran ni eliminan con `migrate`.
4. **Esquema `app`** creado por la migración `core.0001_crear_esquema_app`; las tablas
   propias se declaran con `db_table = '"app"."app_*"'` y llevan `CHECK` e índices.
5. **Referencias lógicas:** las tablas `app_*` guardan `product_id` y `location_id` como
   enteros con índice, sin `ForeignKey` a AdventureWorks. Así las migraciones no dependen
   de tablas que no están bajo su control y la base de pruebas no necesita el dump.
6. **Pruebas:** el alias `aw` se configura como espejo (`MIRROR`) de `default` para no
   crear dos bases; la suite de H05 valida metadatos, router, restricciones e índices.

## Consecuencias

**Positivas**

- La base de datos refuerza el solo lectura aunque una consulta intente escribir.
- Ninguna migración toca AdventureWorks; `makemigrations --check` no detecta cambios.
- Las herramientas del agente pueden usar el ORM sin riesgo de modificar la fuente.
- El esquema `app` se recrea completo en cualquier entorno, incluida la base de pruebas.

**Negativas y riesgos**

- Hay dos conexiones a la misma base; hay que vigilar el número de conexiones en producción.
- La integridad referencial hacia AdventureWorks se valida en servicios, no con claves
  foráneas de PostgreSQL.
- Cualquier consulta nueva debe pasar por `selectors`/`services`; el router no impide
  escribir SQL crudo por el alias `aw`, pero la transacción de solo lectura sí lo rechaza.

## Alternativas consideradas

- **Un solo alias con `app_user`:** descartado porque `app_user` puede escribir en las
  tablas de AdventureWorks y un error del ORM podría modificarlas.
- **Bases de datos separadas:** descartado porque el dump, los permisos y los scripts de
  inicialización ya están preparados para una sola base y el despliegue está pendiente.
- **Claves foráneas de `app_*` hacia AdventureWorks:** descartado porque las tablas de
  origen no se migran y no existen en la base de pruebas.

## Referencias

- `backend/apps/core/routers.py`, `backend/apps/core/models.py`
- `backend/config/settings/base.py` (`DATABASES`, `DATABASE_ROUTERS`)
- `docs/database/extension_app.md`
- `database/scripts/init/02_aw_reader.sh`
