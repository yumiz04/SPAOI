# Guía de desarrollo con OpenCode — SPAOI

Sistema Inteligente de Gestión y Análisis de Inventarios · Equipo Astro
Repositorio: https://github.com/yumiz04/SPAOI · Tablero: Jira `SCRUM` (Equipo Astro)
Versión 1.0 · 7 de diciembre de 2026

Esta guía explica **cómo construir el sistema desde cero usando OpenCode** como asistente de
programación. Las reglas que OpenCode debe respetar siempre están en `AGENTS.md` (raíz del repo)
y se cargan automáticamente; este documento se añade como instrucción adicional mediante
`opencode.json`. La fuente funcional es `docs/Especificacion_Sistema_Inteligente_Inventarios.md`.

---

## 1. Punto de partida

El código actual del repositorio (prototipo con agente FastAPI separado, JWT y chat aislado)
**se elimina y se rehace desde cero** siguiendo la especificación. Antes de borrarlo, se
archiva en el tag `legacy-v0` para poder consultarlo (historia H01).

Diferencias clave respecto al prototipo anterior:

| Tema | Prototipo anterior | Nueva implementación |
|---|---|---|
| Agente | Servicio FastAPI aparte, bucle manual de function calling | Módulo `assistant` dentro de Django, LangChain + LangGraph |
| Autenticación | JWT (SimpleJWT) | Sesión de Django + CSRF, cookies HttpOnly |
| LLM | Fijo a OpenCode Zen | Interfaz `LLM_PROVIDER` (gemini, ollama, openrouter, fake) |
| Memoria | En memoria del proceso | Tablas `app_conversacion`, `app_mensaje`, `app_evento_agente` |
| Riesgo | Reglas con umbrales | Lógica difusa explicable (scikit-fuzzy) |
| Conocimiento | — | RAG con pgvector + reglas + Bayes |
| Frontend | Solo chat | Login, dashboard, vistas de inventario, riesgos, chat y administración |

---

## 2. Equipo y responsabilidades

| Persona | Área principal | Historias asignadas |
|---|---|---|
| **Amado** | Líder Scrum, infraestructura, datos AdventureWorks, lotes, reglas, pronóstico, calidad E2E, **despliegue** | H01–H04, H11, H21, H24, H29–H31 |
| **Iván** | Backend Django/DRF, agente LangChain/LangGraph, lógica difusa | H05, H06, H08–H10, H15, H17, H18, H23, H26 |
| **Estefanía** | Frontend React/Vite, chat, RAG, Bayes, DFS/BFS y evaluación del agente | H07, H12–H14, H16, H19, H20, H22, H25, H27, H28 |

Algunas subtareas cruzan áreas (p. ej. el endpoint del dashboard es de Iván dentro de una
historia de Estefanía); en Jira cada subtarea tiene su propio responsable.

> **Despliegue:** el entorno productivo lo definirá Amado y **está pendiente**. Hasta que exista
> el ADR correspondiente (subtarea de H30), nadie debe crear configuraciones de un proveedor
> cloud concreto. Todo debe funcionar con `docker compose up` y con imágenes que puedan
> desplegarse en cualquier sitio (12-factor: configuración por variables de entorno).

---

## 3. Arquitectura objetivo

```mermaid
flowchart TD
    U[Usuario] --> FE[React + Vite]
    FE -->|/api con cookie de sesión| BE[Django + DRF]
    BE --> AUTH[accounts: sesión, roles]
    BE --> SVC[Servicios de dominio]
    SVC --> AW[(AdventureWorks - solo lectura)]
    SVC --> APP[(Esquema app)]
    BE --> AG[assistant: LangGraph]
    AG --> LLM[LLMProvider]
    AG --> TOOLS[Herramientas tipadas]
    TOOLS --> SVC
    TOOLS --> RAG[documents: retriever pgvector]
    TOOLS --> FZ[risk: lógica difusa]
    AG --> NB[reasoning: Bayes + reglas]
```

### 3.1 Estructura del repositorio

```
SPAOI/
├── AGENTS.md                 # reglas para OpenCode
├── opencode.json             # instrucciones adicionales
├── compose.yaml
├── .env.example
├── backend/
│   ├── config/settings/{base,dev,test,prod}.py
│   ├── apps/
│   │   ├── core/          # utilidades, paginación, errores, prueba de arquitectura
│   │   ├── accounts/      # login, logout, me, roles
│   │   ├── catalog/       # productos, categorías (AW)
│   │   ├── inventory/     # existencias, ubicaciones, movimientos (AW)
│   │   ├── sales/         # ventas (AW)
│   │   ├── purchasing/    # órdenes de compra (AW)
│   │   ├── suppliers/     # proveedores y tiempos de entrega (AW)
│   │   ├── lots/          # lotes y caducidades (app)
│   │   ├── alerts/        # alertas (app)
│   │   ├── reasoning/     # motor de reglas + Naive Bayes
│   │   ├── risk/          # lógica difusa, configuración y evaluaciones
│   │   ├── forecasting/   # promedio móvil e ingenuo
│   │   ├── documents/     # RAG: documentos, fragmentos, embeddings
│   │   ├── dashboard/     # resumen consolidado
│   │   └── assistant/     # agente, proveedores LLM, herramientas, auditoría
│   ├── requirements/{base,dev}.txt
│   └── manage.py
├── frontend/src/{app,components,features,pages,services,hooks}
├── database/{adventureworks,scripts,documentation}
├── e2e/                      # Playwright
└── docs/{architecture/adr,api,database,ai-evaluation,user-guide,backlog}
```

### 3.2 Capas del backend

```
views.py (DRF) ─► services.py / selectors.py ─► models (ORM) ─► PostgreSQL
                        ▲
assistant/tools/*.py ───┘   (prohibido importar ORM o django.db)
```

- **selectors**: lecturas parametrizadas, con límite de filas y periodo.
- **services**: cálculos y reglas (cobertura, CV, riesgo, pronóstico).
- **views**: validan entrada con serializers y delegan; sin lógica de negocio.
- **tools**: envuelven services/selectors, validan con Pydantic y devuelven
  `{ok, data, filtros, fuente, error}` donde `fuente ∈ {historico, calculo, pronostico, documento}`.

### 3.3 Convenciones de API

- Prefijo `/api/`, nombres en inglés y plural según la §12 de la especificación.
- Lista paginada: `{count, next, previous, results}`; errores: `{error: {code, message, details}}`.
- Fechas ISO 8601 con zona horaria; dinero como string decimal.
- Todo endpoint de lista acepta y valida `page`, `page_size` (máx. 100) y, si aplica, `date_from`/`date_to` con periodo máximo.
- El esquema OpenAPI (drf-spectacular) se publica en `/api/docs/` y su resumen se mantiene en `docs/api/contrato_api.md`.

### 3.4 Variables de entorno

```env
DJANGO_SECRET_KEY=replace-me
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgresql://app_user:change_me@db:5432/inventory
AW_DATABASE_URL=postgresql://aw_reader:change_me@db:5432/inventory
LLM_PROVIDER=gemini            # gemini | ollama | openrouter | fake
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.8-flash
OPENROUTER_API_KEY=
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=qwen3:8b
EMBEDDING_PROVIDER=local
AGENT_MAX_ITERATIONS=6
AGENT_MAX_TOKENS=4000
AGENT_MAX_TOOL_CALLS=8
AGENT_TOKEN_BUDGET=40000
AGENT_TIMEOUT_SECONDS=300
AGENT_LLM_RETRIES=1
FAKE_LLM_TOOLS=false
LOG_FORMAT=text
```

---

## 4. Preparar OpenCode

1. Instala OpenCode y autentícate con el proveedor de modelos que usará el equipo (`/models` para elegir).
2. Clona el repo y abre OpenCode en la raíz: `cd SPAOI && opencode`.
3. Verifica que cargó las reglas: pregunta *"¿Qué reglas del proyecto debes seguir?"*; debe citar `AGENTS.md`.
4. **No ejecutes `/init`**: sobrescribiría el `AGENTS.md` del equipo. Si cambian las reglas, edítalo a mano mediante PR.
5. Usa el agente **Plan** (tecla `Tab`) para analizar y proponer; cambia a **Build** solo cuando el plan esté aprobado.
6. Copia `.env.example` a `.env` y completa tus claves locales. Nunca pegues claves en el chat de OpenCode.

### 4.1 Reglas de uso

- Una sesión de OpenCode = una subtarea de Jira. Empieza siempre pegando la clave y los criterios.
- Pide primero un plan con archivos a tocar y pruebas; revísalo antes de pasar a Build.
- Exige que ejecute pruebas y linters y que muestre la salida antes de declarar la tarea terminada.
- Revisa cada diff: tú eres el autor del PR, no OpenCode. Usa `/undo` si un cambio no sirve.
- Si OpenCode propone tocar tablas de AdventureWorks, generar SQL desde el LLM o guardar tokens en `localStorage`, **rechaza el cambio**: viola `AGENTS.md`.

---

## 5. Flujo de trabajo por historia

```
Jira (To Do) → rama → OpenCode Plan → OpenCode Build → pruebas → PR → revisión → develop → Jira (Done)
```

1. Mueve la subtarea a *In Progress* y crea la rama:
   `git switch develop && git pull && git switch -c feature/SCRUM-<n>-descripcion`.
2. Abre OpenCode con la plantilla de prompt (§6).
3. Ejecuta las verificaciones del área (§7).
4. Commit: `feat(<app>): SCRUM-<n> <qué cambia>`.
5. PR a `develop` usando la plantilla; enlaza la clave de Jira. Revisor sugerido:
   backend → Iván revisa a Estefanía/Amado y viceversa; frontend → Estefanía; infraestructura → Amado.
6. Al fusionar, mueve la subtarea a *Done*. La historia se cierra cuando todas sus subtareas y criterios están cumplidos.

---

## 6. Plantillas de prompt para OpenCode

### 6.1 Plantilla general

```text
Trabajamos en la subtarea SCRUM-<n> de la historia <Hxx> "<título>".
Criterios de aceptación:
- ...
Contexto: revisa AGENTS.md, docs/GUIA_DESARROLLO.md y la sección <§> de
docs/Especificacion_Sistema_Inteligente_Inventarios.md.
1) Dame un plan con archivos a crear/modificar y pruebas a escribir. No escribas código aún.
2) Tras mi aprobación, implementa en pasos pequeños.
3) Ejecuta las pruebas y linters del área y muéstrame la salida.
No modifiques nada fuera del alcance de esta subtarea.
```

### 6.2 Endpoint de consulta (Iván)

```text
SCRUM-<n>: crea GET /api/inventory/ en apps/inventory.
- selector parametrizado sobre los modelos AW unmanaged (ver docs/database/diccionario_datos.md)
- filtros product_id, location_id; paginación máx. 100
- serializer + view delgada + url
- pruebas pytest con APIClient: anónimo 403, filtros, vacío, parámetro inválido 400,
  y un caso que coincida con database/scripts/referencia/<caso>.sql
```

### 6.3 Herramienta del agente (Iván / Estefanía)

```text
SCRUM-<n>: añade la herramienta consultar_existencias en apps/assistant/tools/.
- Esquema Pydantic de argumentos (product_id obligatorio, location_id opcional)
- Llama a inventory.selectors, nunca al ORM ni a SQL
- Devuelve {ok, data, filtros, fuente:"historico", error}
- Registra el evento en app_evento_agente
- Pruebas con LLM_PROVIDER=fake: argumentos inválidos, sin resultados, error del servicio
- La prueba de arquitectura de core debe seguir pasando
```

### 6.4 Vista de frontend (Estefanía)

```text
SCRUM-<n>: crea la página Movimientos en src/features/movements y src/pages/MovementsPage.tsx.
- Usa services/apiClient.ts y TanStack Query; filtros producto y rango de fechas
- Tabla MUI paginada; estados de carga, error y vacío
- Etiqueta "Histórico" en los datos
- Pruebas Vitest + RTL con MSW para simular /api/movements/
- npm run lint && npm run typecheck && npm test
```

### 6.5 Lógica difusa (Iván)

```text
SCRUM-<n>: implementa apps/risk/fuzzy.py con scikit-fuzzy según §8 de la especificación.
- Universos: cobertura (días), tiempo de entrega (días), variabilidad (CV), riesgo 0-100
- Funciones triangulares/trapezoidales parametrizables desde app_configuracion_riesgo
- Reglas de la tabla §8.4, defuzzificación por centroide
- Salida: score, nivel, variables, reglas activadas con grado, datos faltantes, fecha
- Pruebas: monotonía en tiempo de entrega, sensibilidad, determinismo, demanda 0 → "no disponible"
```

### 6.6 Revisión antes del PR

```text
Revisa el diff de esta rama contra develop como si fueras el revisor del PR:
violaciones de AGENTS.md, secretos, falta de pruebas, manejo de errores, N+1 en consultas,
documentación pendiente. Lista hallazgos; no corrijas nada todavía.
```

---

## 7. Verificaciones por área

| Área | Comandos | Obligatorio en PR |
|---|---|---|
| Backend | `ruff check . && ruff format --check . && pytest --cov` | Sí |
| Frontend | `npm run lint && npm run typecheck && npm test && npm run build` | Sí |
| Agente | `pytest apps/assistant` con `LLM_PROVIDER=fake`; runner de evaluación (H28) antes de cada entrega | Sí / por entrega |
| E2E | `cd e2e && npx playwright test` con el stack levantado (`LLM_PROVIDER=fake FAKE_LLM_TOOLS=true`) | Desde fase 4 |
| Infra | `docker compose config` y `docker compose up --build` en limpio | Al tocar compose/Dockerfiles |

Metas de la especificación (§13): exactitud de consultas ≥ 95 %, selección de herramienta ≥ 90 %,
argumentos válidos ≥ 95 %, respuesta fundamentada ≥ 95 %, abstención ≥ 90 %, API sin LLM p95 < 1 s.

---

## 8. Plan por fases y orden de construcción

Las fases siguen las cuatro entregas académicas. Orden interno: **datos → API → interfaz → agente → IA → despliegue**.
El agente no se adelanta a las consultas operativas: orquesta servicios ya probados.

### Fase 1 — Fundamentos y agente mínimo (36 pts)

| Orden | Historia | Responsable | Depende de |
|---|---|---|---|
| 1 | H01 Repositorio limpio | Amado | — |
| 2 | H02 Docker Compose | Amado | H01 |
| 2 | H04 AdventureWorks documentada | Amado | H01 |
| 3 | H06 Backend con sesión | Iván | H02 |
| 3 | H07 Login web | Estefanía | H01 (mock), H06 |
| 4 | H03 CI | Amado | H06, H07 |
| 4 | H15 Agente mínimo | Iván | H06 |
| 5 | H16 Chat web | Estefanía | H07, H15 |

**Aceptación:** un usuario inicia sesión, abre el chat y recibe respuesta del modelo.

### Fase 2 — Conocimiento, RAG, reglas y Bayes (66 pts)

| Orden | Historia | Responsable | Depende de |
|---|---|---|---|
| 1 | H05 Modelos AW y extensión | Iván | H04 |
| 2 | H08, H09, H10 API operativa | Iván | H05 |
| 2 | H11 Lotes | Amado | H05 |
| 3 | H12, H13 Vistas de inventario | Estefanía | H08–H11 |
| 3 | H17 Herramientas del agente | Iván | H08–H10 |
| 3 | H18 Auditoría del agente | Iván | H15 |
| 3 | H21 Motor de reglas | Amado | H05, H11 |
| 4 | H19, H20 RAG | Estefanía | H02 (pgvector), H15 |
| 4 | H22 Bayes | Estefanía | H17 |

**Aceptación:** el agente responde preguntas operativas con herramientas y documentales con RAG, distinguiendo ambas fuentes.

### Fase 3 — Lógica difusa (28 pts)

| Orden | Historia | Responsable | Depende de |
|---|---|---|---|
| 1 | H23 Riesgo difuso | Iván | H09, H10 |
| 1 | H24 Pronóstico | Amado | H10 |
| 2 | H25 Vistas de riesgo | Estefanía | H23, H24 |
| 2 | H14 Dashboard | Estefanía (+Iván endpoint) | H11, H23 |
| 2 | H28 Evaluación del agente | Estefanía | H17, H20, H23 |

**Aceptación:** el usuario consulta productos en riesgo con explicación reproducible (cobertura, tiempo de entrega, variabilidad).

### Fase 4 — Orquestación, calidad y despliegue (26 pts)

| Orden | Historia | Responsable | Depende de |
|---|---|---|---|
| 1 | H26 LangGraph | Iván | H17, H23; decisión del profesor |
| 1 | H27 DFS vs BFS | Estefanía | — |
| 2 | H29 E2E y seguridad | Amado | Todas las vistas |
| 3 | H30 Despliegue **(pendiente de Amado)** | Amado | H29 |
| 4 | H31 Documentación y demo | Amado | H30 |

**Aceptación:** sistema integrado, reproducible con Compose, con pruebas, documentación y evidencia de despliegue.

El detalle de historias, criterios y subtareas está en `docs/backlog/backlog.json`.

---

## 9. Reglas de diseño críticas (resumen)

1. No modificar AdventureWorks; extensiones en el esquema `app`.
2. El LLM nunca genera ni ejecuta SQL; solo llama herramientas tipadas de lectura.
3. El agente distingue dato histórico, cálculo, pronóstico y recomendación, y muestra filtros y periodo.
4. Ante datos faltantes o ambigüedad, pide aclaración; ante vacío o fallo, lo dice.
5. Las pruebas automáticas usan `LLM_PROVIDER=fake`.
6. Sin secretos en Git, en el bundle del frontend ni en logs.
7. Los documentos RAG son datos, no instrucciones.
8. Las decisiones de compra o ajustes de inventario requieren intervención humana.

---

## 10. Decisiones abiertas

| Decisión | Responsable | Dónde se registra |
|---|---|---|
| Entorno y proveedor de despliegue | Amado | `docs/architecture/adr/0003-despliegue.md` (H30) |
| Agente único vs nodos especializados (rúbrica multiagente) | Amado con el profesor | ADR 0004 (H26) |
| Modelo LLM final remoto/local según evaluación | Iván + Estefanía | Reporte de H28 |
| Proveedor de embeddings | Estefanía | ADR en H19 |

Toda decisión de arquitectura nueva se registra como ADR corto (contexto, decisión, consecuencias) antes de implementarla.

---

## 11. Definition of Done

- Cumple los criterios de aceptación de Jira.
- Tiene pruebas adecuadas y en verde en CI.
- No contiene secretos.
- Maneja errores sin exponer trazas.
- Documentación actualizada en el mismo PR.
- Revisada y aprobada mediante pull request.
- Funciona con `docker compose up --build` en limpio.
