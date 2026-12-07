# SPAOI — Sistema Inteligente de Gestión y Análisis de Inventarios

Proyecto académico del Equipo Astro. La base de datos y los servicios de negocio son la
fuente de verdad; la IA interpreta, coordina y explica. El LLM nunca inventa datos ni
ejecuta decisiones operativas.

## Estado

H01 completada: repositorio limpio, estructura base y estrategia de ramas. H02 completada:
`compose.yaml` levanta PostgreSQL 16 + pgvector y el perfil opcional de Ollama. H04 completada:
AdventureWorks se restaura al crear el volumen, con diccionario de datos y once consultas de
referencia. Los servicios `backend` y `frontend` llegan en H06 y H07. El prototipo anterior
queda archivado en el tag `legacy-v0`.

## Stack

| Área | Tecnología |
|---|---|
| Backend | Python 3.12, Django 5.2 + Django REST Framework, sesión de Django + CSRF |
| Frontend | React + Vite + TypeScript, Material UI, React Router, TanStack Query |
| Base de datos | PostgreSQL 16 + pgvector; AdventureWorks como fuente operativa de solo lectura |
| Agente | LangChain + LangGraph, un solo agente con herramientas en `backend/apps/assistant` |
| IA adicional | Lógica difusa (`scikit-fuzzy`) para riesgo; Naive Bayes para intención; reglas de negocio |
| Pruebas | pytest + pytest-django, Vitest + React Testing Library, Playwright |
| Entorno | Docker Compose (`compose.yaml`) |

## Estructura

```
backend/   config/ (settings base|dev|test|prod) · apps/ · requirements/
frontend/  src/{app,components,features,pages,services,hooks}
database/  adventureworks/ · scripts/ · documentation/
e2e/       pruebas Playwright
docs/      architecture/adr · api · database · ai-evaluation · user-guide · backlog
```

Cada app de Django sigue `models.py` → `selectors.py` / `services.py` → `serializers.py` →
`views.py` → `urls.py` → `tests/`. Las vistas no contienen lógica de negocio y las
herramientas del agente llaman a `selectors`/`services`, nunca al ORM ni a SQL.

## Documentación

- [Guía de desarrollo](docs/GUIA_DESARROLLO.md)
- [Especificación funcional](docs/Especificacion_Sistema_Inteligente_Inventarios.md)
- [Diccionario de datos de AdventureWorks](docs/database/diccionario_datos.md)
- [Consultas de referencia de los 11 casos de uso](database/scripts/referencia/README.md)
- [Backlog del equipo](docs/backlog/BACKLOG.md)
- [Decisiones de arquitectura (ADR)](docs/architecture/adr/)
- Reglas obligatorias del proyecto: [AGENTS.md](AGENTS.md)

## Puesta en marcha

Requisitos: Docker con Compose v2. Copia `.env.example` a `.env` y ajusta tus valores
locales; `.env` está ignorado por Git.

```bash
cp .env.example .env        # PowerShell: Copy-Item .env.example .env
docker compose up -d db
docker compose ps
docker compose exec db psql -U app_user -d inventory -c "\dx"
docker compose exec db psql -U app_user -d inventory -c "SELECT count(*) FROM sales.salesorderheader;"
docker compose down         # conserva el volumen; `docker compose down -v` borra los datos
```

| Servicio | Puerto host | Estado |
|---|---|---|
| `db` | 5432 (`DB_PORT`) | PostgreSQL 16 + pgvector, AdventureWorks restaurada, `aw_reader` de solo lectura |
| `ollama` | 11434 | H02, perfil `ollama` |
| `backend` | 8000 | H06 |
| `frontend` | 5173 | H07 |

Al inicializar el volumen, `database/scripts/init/` crea la extensión `vector`, restaura
AdventureWorks desde `database/adventureworks/adventureworks.dump` y crea el usuario
`aw_reader`. La restauración tarda unos segundos; si la consulta de recuento devuelve
`31465`, la base está lista. Para recargar los datos: `docker compose down -v` y de nuevo
`docker compose up -d db`.

AdventureWorks se consulta con `aw_reader` (solo `SELECT`); `app_user` es el usuario de la
aplicación y de las migraciones de Django. Las credenciales de desarrollo por defecto
(`change_me`) sirven sólo en local y se cambian en `.env`.

LLM local (opcional):

```bash
docker compose --profile ollama up -d
```

Descarga `OLLAMA_MODEL` (por defecto `qwen3:8b`) en el volumen `ollama_models`; solo la
primera vez. `docker compose up --build` con `backend` y `frontend` funcionará cuando
existan H06 y H07.

## Ramas y commits

`main` y `develop`; una rama por subtarea `feature/SCRUM-<n>-descripcion-corta`; commits en
español con Conventional Commits y clave de Jira (`feat(inventory): SCRUM-12 ...`); PR a
`develop` con una revisión. Detalle en
[ADR 0002](docs/architecture/adr/0002-estrategia-de-ramas.md).

## Despliegue: pendiente de definir por Amado

El entorno productivo y el proveedor de despliegue están **pendientes** de la decisión de
Amado (H30). Hasta que exista el ADR correspondiente no se crean configuraciones de ningún
proveedor cloud: todo debe funcionar con `docker compose up` y configurarse por variables de
entorno (12-factor).
