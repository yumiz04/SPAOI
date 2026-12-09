# Pruebas E2E, seguridad y observabilidad (H29)

Cubre la §14.4 (flujo E2E), la §14.5 (seguridad) y la medición p95 de la §13.5.

## Flujo E2E con Playwright (§14.4)

La suite está en `e2e/`, en la raíz del repositorio, y se ejecuta contra el stack de Docker
Compose levantado. `e2e/tests/flujo-critico.spec.ts` recorre en una sola sesión los diez
pasos de la §14.4:

| Paso | Comprobación |
|---|---|
| 1. Inicia sesión | Formulario de acceso → redirige a `/dashboard`. |
| 2. Dashboard | Se muestran los indicadores. |
| 3. Productos y existencias | Busca «Water Bottle», abre el detalle del producto 870 y ve sus existencias por ubicación. |
| 4. Movimientos por periodo | Cambia las fechas a abril de 2014; la API responde 200 con ese periodo y se muestra la tabla. |
| 5. Alertas de riesgo | Abre Riesgos; la API responde 200 y se muestra la tabla o el estado vacío. |
| 6. Abre el asistente | Navega a `/assistant`. |
| 7. Envía una pregunta | Escribe «Water Bottle» y pulsa Enter. |
| 8. El agente ejecuta una herramienta | Aparece `buscar_productos` en «Herramientas usadas». |
| 9. Respuesta basada en datos | La respuesta cita el total y el nombre del producto encontrados, y la fuente. |
| 10. Cierra sesión | Menú de usuario → «Cerrar sesión»; `/dashboard` vuelve a pedir acceso. |

**Agente determinista.** El proveedor `fake` nunca llama herramientas, que es la línea base de
la evaluación (H28). Con `FAKE_LLM_TOOLS=true`, busca el mensaje del usuario con
`buscar_productos` y resume solo lo que devuelve la herramienta. Así el paso 8 se comprueba sin
un LLM real ni cuota. Por defecto está desactivado.

**Usuario de prueba.** `e2e/global-setup.ts` hace lo siguiente:
- comprueba que el backend usa `fake` con herramientas;
- ejecuta `setup_roles`;
- crea o actualiza el usuario `e2e-analista`, con rol analista y una contraseña aleatoria
  generada en cada ejecución. La contraseña no se guarda en ningún archivo.

```bash
# Una vez: dependencias y navegador
cd e2e && npm install && npm run install-browser

# Backend con el agente determinista (el resto del stack, como siempre)
LLM_PROVIDER=fake FAKE_LLM_TOOLS=true docker compose up -d
cd e2e && npm test              # = npx playwright test; E2E_BASE_URL cambia el destino
docker compose up -d backend    # vuelve a la configuración de .env
```

Las trazas y capturas de las pruebas fallidas quedan en `e2e/test-results/`, y el reporte HTML
en `e2e/playwright-report/` (ambos ignorados por git).

### Prueba de humo con el LLM real

`npm test` nunca llama a un LLM real. Para comprobar que el proveedor configurado en `.env`
(`gemini`, `ollama` u `openrouter`) funciona de punta a punta hay una prueba aparte,
`e2e/tests-llm/agente-real.spec.ts`, que solo envía **dos mensajes** al agente desde la interfaz:

| Pregunta | Comprobación |
|---|---|
| Busca «Water Bottle - 30 oz.» y su ID | Usa `buscar_productos`, responde 870 y cita AdventureWorks. |
| Días de anticipación de la alerta de caducidad | Usa `buscar_politicas_inventario`, responde 30 días y cita `politica_caducidad`. |

Las comprobaciones toleran la redacción libre del modelo, pero exigen la herramienta, el dato
y la fuente. `e2e/global-setup-llm.ts` rechaza el proveedor `fake`, carga los documentos base
(idempotente) y crea el usuario de prueba como el flujo determinista.

```bash
docker compose up -d backend    # backend con el LLM de .env (no con fake)
cd e2e && npm run test:llm      # = playwright test -c playwright.llm.config.ts
```

**Costo y tiempo.** Cada ejecución consume unos 30 000 tokens de entrada y 2 000 de salida:
menos de 1 centavo de dólar con `anthropic/claude-haiku-5.5` en OpenRouter y nada con modelos
`:free` u Ollama. Con Haiku tarda unos 20 s (45 s con la preparación); con Ollama local, varios
minutos (`E2E_LLM_TIMEOUT_MS`, 10 min por defecto). Es manual: no corre en `npm test` ni en CI.

## Pruebas de seguridad (§14.5)

| Punto de la §14.5 | Dónde se prueba |
|---|---|
| Usuario anónimo no accede a endpoints protegidos | `backend/apps/core/tests/test_security.py`: recorre **todas** las rutas `api/` del resolvedor de URLs con cada método. Solo `csrf`, `login`, `schema` y `docs` son públicas. `e2e/tests/seguridad.spec.ts`: las páginas redirigen a `/login`. |
| Usuario sin permiso no accede a administración | `test_security.py`: el admin de Django exige `is_staff`, y un analista recibe 403 en lotes, parámetros de riesgo y documentos. |
| CSRF en operaciones que modifican datos | `test_security.py`: cada POST, PUT, PATCH y DELETE de la API sin token responde 403 `csrf_failed`, incluido el login. E2E: la API rechaza un POST sin token. |
| Inyección SQL mediante filtros o mensajes | `test_security.py`: cuatro cargas SQL en ocho filtros de listas responden 200 o 400, nunca un error de base de datos. Una carga SQL en el chat llega a la herramienta como texto. |
| El agente no ejecuta SQL arbitrario | `test_security.py`: ninguna herramienta acepta SQL ni escribe. Análisis estático en `apps/assistant/tests/test_tools_architecture.py` (H17). |
| Las claves API no aparecen en el bundle ni en logs | `test_security.py`: con claves configuradas, ni el chat ni la API las escriben en el log. `e2e/tests/seguridad.spec.ts`: el JavaScript que recibe el navegador no contiene claves ni los nombres de sus variables. |
| Los documentos RAG no modifican las instrucciones | `apps/documents/tests/test_safety.py` y `apps/assistant/tests/test_rag_tool.py` (H20). |
| Los errores no exponen trazas ni secretos | `test_security.py`: un fallo inesperado devuelve un 500 genérico, y un fallo del proveedor LLM, «Agente no disponible»; ninguno incluye la traza ni el mensaje con el secreto. |

## Observabilidad

**Logs estructurados** (`backend/apps/core/observability.py`):
- `RequestLogMiddleware` escribe una línea por solicitud con `request_id`, `metodo`, `ruta`,
  `estado`, `duracion_ms` y `usuario_id`. La `ruta` es el **patrón**
  (`api/products/<int:product_id>/`), nunca la URL concreta ni la query string, que pueden
  llevar datos del usuario. No se registran cuerpos, cabeceras ni cookies.
- Cada respuesta lleva la cabecera `X-Request-ID`. Un identificador entrante se conserva solo
  si es seguro (8–64 caracteres alfanuméricos o guiones); si no, se genera uno nuevo.
- Todos los logs de la solicitud, como los de las herramientas del agente, llevan su
  `request_id`.
- `LOG_FORMAT=json` escribe una línea JSON por registro. Con `text`, el valor por defecto, el
  formato es legible y también incluye el `request_id`. De las excepciones, el JSON solo
  registra el tipo.

```json
{"ts": "2026-12-09T05:00:17.568063+00:00", "nivel": "INFO", "logger": "apps.core.requests", "mensaje": "Solicitud atendida.", "request_id": "587eb2f678434ac3b6f4bd14a556452d", "metodo": "GET", "ruta": "api/products/", "estado": 403, "duracion_ms": 4.0}
```

El agente registra además, por mensaje, el motivo de salida del grafo, las iteraciones, las
herramientas, los tokens y los reintentos (H26).

**Salida estructurada del agente en el log** (`AGENT_LOG_STRUCTURED=true`, desactivado por
defecto). Pensado para demostraciones y depuración: con `docker compose logs -f backend` se ve,
por cada mensaje,

- cada herramienta con los argumentos que generó el modelo (validados por su esquema Pydantic)
  y su resultado `{ok, data, filtros, fuente, error}`;
- la respuesta estructurada que recibe el frontend: `tools_used`, `sources`, un resumen de
  `items` y el motivo de salida.

El log no incluye el mensaje del usuario ni el texto de la respuesta. De `data.resultados` solo
escribe las 3 primeras filas, con textos de como máximo 200 caracteres, y oculta las claves que
parezcan secretos (los mismos límites que la auditoría de H18).

```text
INFO … apps.assistant.services [9f2c…] Agente · herramienta 1/1: buscar_productos (12 ms)
argumentos = {
  "texto": "Water Bottle"
}
resultado = {
  "ok": true,
  "filtros": {"texto": "Water Bottle", "limite": 20},
  "fuente": "AdventureWorks · production.product",
  "error": null,
  "data": {"total": 1, "mostrados": 1, "truncado": false, "notas": [], "resultados": [ … ]}
}
INFO … apps.assistant.services [9f2c…] Agente · respuesta estructurada = {
  "motivo_fin": "respuesta",
  "tools_used": ["buscar_productos"],
  "sources": ["AdventureWorks · production.product"],
  …
}
```

**Medición p95** (`python manage.py measure_performance [--repeticiones N] [--markdown F]`):
- mide 15 endpoints GET sin LLM a través de toda la pila de Django, con sesión y en el mismo
  proceso, sin red ni proxy;
- mide las 9 consultas operativas del agente (`run_tool`) con los argumentos del dataset de
  evaluación;
- todo ocurre en una transacción que se revierte, así que no deja usuario ni evaluaciones.
  El tiempo del LLM se mide aparte (§13.5; ver la evaluación del agente).

Resultado del 2026-12-09 en el entorno local de referencia (Docker Desktop, 30 repeticiones):

| Grupo | Meta p95 (§13.5) | Peor p95 | Cumple |
|---|---|---|---|
| API sin LLM (15 endpoints) | < 1000 ms | 108.5 ms (pronósticos) | sí |
| Consultas operativas (9 herramientas) | < 2000 ms | 82.0 ms (`consultar_ventas`) | sí |

| API sin LLM | p50 ms | p95 ms |
|---|---|---|
| Dashboard | 24.3 | 38.2 |
| Productos | 6.5 | 9.1 |
| Detalle de producto | 4.8 | 5.4 |
| Categorías | 4.9 | 6.2 |
| Existencias | 5.4 | 7.4 |
| Ubicaciones | 3.6 | 4.7 |
| Movimientos | 25.4 | 30.6 |
| Ventas | 69.5 | 79.0 |
| Tendencia de ventas | 30.8 | 32.9 |
| Órdenes de compra | 11.9 | 16.9 |
| Proveedores | 10.2 | 12.9 |
| Riesgos | 20.4 | 23.0 |
| Pronósticos | 23.8 | 108.5 |
| Hallazgos de reglas | 11.7 | 13.5 |
| Lotes | 3.2 | 8.6 |

| Consulta operativa | p50 ms | p95 ms |
|---|---|---|
| `buscar_productos` | 5.5 | 7.7 |
| `consultar_existencias` | 2.5 | 3.0 |
| `consultar_movimientos` | 20.3 | 31.5 |
| `consultar_ventas` | 68.9 | 82.0 |
| `consultar_ordenes_compra` | 7.8 | 9.4 |
| `consultar_proveedores` | 4.2 | 4.8 |
| `evaluar_riesgo_desabasto` | 17.8 | 19.9 |
| `evaluar_reglas_negocio` | 3.8 | 4.1 |
| `consultar_pronostico` | 28.0 | 45.6 |

## Hallazgos

- **Fechas del periodo en el frontend:** si se cambia «Hasta» antes de que el componente
  procese el nuevo «Desde», el valor anterior de «Desde» vuelve a la URL (`PeriodFields` envía
  ambas fechas en cada cambio). El E2E espera la consulta de cada fecha antes de cambiar la
  siguiente. La corrección del componente queda fuera de esta historia.
- **Vitest en paralelo:** con todos los workers por defecto, en un equipo cargado algunas
  pruebas del frontend fallan por tiempo y cada vez son otras. Con `--maxWorkers=2` pasan las
  100. No se cambió la configuración.
- El esquema OpenAPI (`/api/schema/`) y Swagger (`/api/docs/`) son públicos. Conviene
  revisarlo para el despliegue (H30).
