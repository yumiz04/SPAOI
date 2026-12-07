# ADR 0002 — Estrategia de ramas y commits

- **Estado:** aceptado
- **Fecha:** 2026-12-07
- **Decisores:** Equipo Astro (Amado, Iván, Estefanía)
- **Historia:** H01 — Repositorio limpio con estructura base

## Contexto

El equipo trabaja en paralelo sobre backend, frontend e infraestructura, con historias y
subtareas en Jira (`SCRUM`). Se necesita un flujo simple que proteja `main`, permita
revisiones cruzadas y relacione cada cambio con su subtarea.

## Decisión

**Ramas permanentes**

- `main`: estado entregable; solo recibe fusiones desde `develop` al cierre de cada entrega.
- `develop`: integración continua del equipo; recibe los pull requests de las ramas de trabajo.

**Ramas de trabajo**

- `feature/SCRUM-<n>-descripcion-corta` para historias y subtareas.
- `fix/SCRUM-<n>-descripcion-corta` para correcciones.
- Se crean desde `develop` actualizado y se eliminan al fusionarse.

**Commits**

- En español, formato Conventional Commits con la clave de Jira:
  `feat(inventory): SCRUM-12 endpoint de existencias`.
- Tipos habituales: `feat`, `fix`, `chore`, `docs`, `test`, `refactor`.
- Un commit por cambio coherente; sin mezclar refactors ajenos a la subtarea.

**Pull requests**

- Destino `develop`, usando `.github/pull_request_template.md`.
- Requieren pruebas del área en verde y **una revisión** humana según `.github/CODEOWNERS`:
  backend → Iván, frontend → Estefanía, infraestructura/datos/docs → Amado.
- No se fusiona con pruebas rojas ni con secretos en el diff.

**Cierres de entrega**

- `develop` → `main` al cerrar cada fase, con el visto bueno del equipo.
- El prototipo anterior queda archivado en el tag anotado `legacy-v0`.

## Consecuencias

**Positivas**

- `main` permanece estable y demostrable en cada entrega.
- La clave de Jira en rama y commit permite trazar cambios y auditoría.
- Las revisiones cruzadas evitan que una sola persona acumule conocimiento crítico.

**Negativas y riesgos**

- Dos ramas permanentes añaden un paso de integración que el equipo debe respetar.
- Ramas de vida larga generan conflictos; se recomienda integrar a diario.
- Los marcadores de usuario en `CODEOWNERS` deben sustituirse antes de exigir revisiones
  automáticas.

## Alternativas consideradas

- **Trunk-based con `main` únicamente:** descartado por el tamaño del equipo y la necesidad de
  una rama de integración para las entregas académicas.
- **GitFlow completo con `release/*` y `hotfix/*`:** descartado por ceremonias innecesarias
  para el calendario del proyecto.

## Referencias

- `AGENTS.md` § Flujo de trabajo
- `docs/GUIA_DESARROLLO.md` §5
