# SPAOI — Sistema Inteligente de Gestión y Análisis de Inventarios

Proyecto académico del Equipo Astro. La base de datos y los servicios de negocio son la
fuente de verdad; la IA interpreta, coordina y explica. El LLM nunca inventa datos ni
ejecuta decisiones operativas.

## Estado

H01 completada: repositorio limpio, estructura base y estrategia de ramas. Todavía no hay
código de Django, React ni Docker; llega en H02 (Compose), H06 (backend) y H07 (login web).
El prototipo anterior queda archivado en el tag `legacy-v0`.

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
- [Backlog del equipo](docs/backlog/BACKLOG.md)
- [Decisiones de arquitectura (ADR)](docs/architecture/adr/)
- Reglas obligatorias del proyecto: [AGENTS.md](AGENTS.md)

## Puesta en marcha

Pendiente de H02: el entorno se levantará con `docker compose up --build` una vez exista
`compose.yaml`. Copia `.env.example` a `.env` y completa tus valores locales; `.env` está
ignorado por Git.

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
