# ADR 0001 — Stack y arquitectura base

- **Estado:** aceptado
- **Fecha:** 2026-12-07
- **Decisores:** Equipo Astro (Amado, Iván, Estefanía)
- **Historia:** H01 — Repositorio limpio con estructura base

## Contexto

El prototipo anterior (agente FastAPI separado, JWT y chat aislado) se archiva en el tag
`legacy-v0` y el sistema se reconstruye según la especificación funcional. Se necesita un
stack que permita entregar las cuatro fases académicas con un equipo de tres personas,
ejecución local reproducible y bajo costo, manteniendo la base de datos y los servicios de
negocio como fuente de verdad.

## Decisión

| Área | Decisión | Motivo |
|---|---|---|
| Backend | Python 3.12, Django 5.2 + Django REST Framework | ORM, autenticación, admin y API en un solo marco |
| Autenticación | Sesión de Django + CSRF, cookies `HttpOnly` | Apropiada para una SPA propia; evita JWT y rotación de tokens |
| Frontend | React + Vite + TypeScript, Material UI, React Router, TanStack Query | Desarrollo rápido de SPA, componentes de tabla y formularios |
| Base de datos | PostgreSQL 16 + pgvector | Datos relacionales y embeddings en el mismo motor |
| Datos operativos | AdventureWorks (port PostgreSQL), solo lectura, usuario `aw_reader` | Fuente histórica realista sin modificarla |
| Agente | LangChain + LangGraph, un solo agente con herramientas en `backend/apps/assistant` | Orquesta servicios ya probados; aislable si la rúbrica exige un servicio aparte |
| IA adicional | Lógica difusa (`scikit-fuzzy`) para riesgo, Naive Bayes para intención, reglas de negocio | Explicabilidad y bajo costo de cómputo |
| Pruebas | pytest + pytest-django, Vitest + React Testing Library, Playwright | Cobertura de servicios, componentes y flujos completos |
| Entorno | Docker Compose (`compose.yaml`) | Reproducibilidad para todo el equipo |

Reglas asociadas:

- El LLM nunca genera ni ejecuta SQL; solo llama herramientas tipadas de lectura.
- Las extensiones viven en el esquema `app`; las tablas de AdventureWorks no se modifican.
- Las pruebas automáticas usan `LLM_PROVIDER=fake` y no dependen de una API real.
- Los secretos solo viven en `.env`; las claves de LLM nunca llegan al frontend.

## Consecuencias

**Positivas**

- Un único backend reduce la complejidad operativa y facilita la integración del agente.
- La sesión de Django evita implementar JWT y simplifica CSRF y permisos.
- pgvector mantiene documentos y datos relacionales en una sola base.
- La interfaz `LLM_PROVIDER` permite comparar modelos remotos y locales sin acoplar el agente.

**Negativas y riesgos**

- Django acopla el agente al backend; extraerlo a FastAPI requeriría trabajo adicional.
- pgvector y AdventureWorks comparten instancia: hay que vigilar rendimiento y permisos.
- La calidad del agente depende del modelo elegido; se evalúa en H28.
- El despliegue productivo sigue abierto y no debe anticiparse con configuraciones cloud.

## Alternativas consideradas

- **FastAPI separado + JWT (prototipo anterior):** descartado por duplicar servicios y
  añadir autenticación y despliegue innecesarios para el alcance.
- **Microservicios desde el inicio:** descartado por costo operativo sin tareas asíncronas
  que lo justifiquen.
- **Base documental aparte para RAG:** descartado frente a pgvector, que evita un motor extra.

## Referencias

- `docs/Especificacion_Sistema_Inteligente_Inventarios.md` §3, §4 y §17
- `docs/GUIA_DESARROLLO.md` §3 y §9
- `AGENTS.md`
