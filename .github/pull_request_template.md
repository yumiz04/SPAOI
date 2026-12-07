# Plantilla de pull request

## Clave de Jira

SCRUM-<n> — <título de la historia o subtarea>

## Qué cambia

<!-- Resumen breve y verificable. Enumera los archivos o módulos principales. -->

## Cómo se probó

<!-- Comandos ejecutados y resultado. Ejemplos:
- Backend: `docker compose exec backend ruff check . && ruff format --check . && pytest`
- Frontend: `npm run lint && npm run typecheck && npm test && npm run build`
- E2E: `npx playwright test`
- Manual: pasos y evidencia
-->

## Checklist (Definition of Done)

- [ ] Cumple los criterios de aceptación de Jira
- [ ] Pruebas del área en verde y reportadas arriba
- [ ] Sin secretos: no se confirma `.env`, claves ni tokens; `.env.example` está al día
- [ ] Manejo de errores sin exponer trazas ni datos sensibles
- [ ] Documentación actualizada en el mismo PR (`docs/api`, `docs/database`, README)
- [ ] Sin cambios fuera del alcance de la subtarea
- [ ] Funciona con `docker compose up --build` en limpio (cuando aplique)
- [ ] Revisado y aprobado por una persona (ver `.github/CODEOWNERS`)

## Notas para el revisor

<!-- Riesgos, decisiones abiertas, capturas o pasos manuales pendientes. -->
