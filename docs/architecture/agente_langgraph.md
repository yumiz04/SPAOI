# Agente orquestado con LangGraph (H26)

El agente es un **único agente** (§7.1 y §16 de la especificación) cuyo ciclo de decisión,
ejecución y respuesta está modelado como un grafo de estados de LangGraph
(`backend/apps/assistant/graph.py`). Las herramientas siguen siendo funciones de consulta, no
agentes autónomos. `AgentService.chat` y la evaluación del agente (H28) usan el mismo grafo a
través de `services.run_agent`.

> **Decisión pendiente de confirmar con el profesor (subtarea de Amado):** agente único frente a
> nodos o agentes especializados. Esta implementación sigue la propuesta de la §16: un agente
> único y un grafo que controla estados, llamadas a herramientas y validaciones. Si el profesor
> exige nodos especializados, el grafo admite separarlos sin cambiar la interfaz del chat.

## Diagrama

Generado desde el grafo compilado (`build_agent_graph(...).get_graph().draw_mermaid()`) y
anotado con las condiciones de cada transición. Las líneas punteadas son transiciones
condicionales.

```mermaid
graph TD;
    inicio([inicio]) --> interpretar
    interpretar --> planificar
    planificar -. "pidió herramientas<br/>y caben en el límite" .-> ejecutar_herramienta
    planificar -. "respuesta final, límite de tiempo<br/>o demasiadas herramientas" .-> responder
    ejecutar_herramienta --> validar
    validar -. "dentro de los límites" .-> planificar
    validar -. "límite alcanzado o<br/>llamadas repetidas" .-> responder
    responder --> fin([fin])
```

## Estado

`AgentState` (TypedDict) viaja entre los nodos:

| Campo | Contenido |
|---|---|
| `messages` | Mensaje del usuario, turnos del LLM y resultados de herramientas (`add_messages`). |
| `system_prompt` | Prompt del sistema con la pista de intención de Naive Bayes (H22). |
| `inicio` | Instante de inicio, para el límite de tiempo. |
| `iteraciones` | Llamadas al LLM hechas. |
| `herramientas` | Llamadas a herramientas ejecutadas. |
| `tokens` | Tokens consumidos (entrada + salida) según `usage_metadata` del proveedor. |
| `reintentos` | Reintentos por fallos transitorios del proveedor. |
| `motivo_fin` | Motivo de salida; vacío mientras el ciclo continúa. |

## Nodos

| Nodo | Qué hace |
|---|---|
| `interpretar` | Toma el mensaje del usuario, arma el prompt del sistema con la pista de intención e inicializa contadores. |
| `planificar` | Comprueba el tiempo y llama al LLM con las herramientas enlazadas. El LLM decide si llama herramientas o responde. Reintenta fallos transitorios. |
| `ejecutar_herramienta` | Ejecuta cada llamada pedida con `run_tool`, que valida los argumentos con Pydantic y devuelve `{ok, data, filtros, fuente, error}` sin lanzar excepciones. Mide la duración para la auditoría (H18). |
| `validar` | Detecta llamadas repetidas (mismo nombre y argumentos que una anterior) y comprueba los límites de iteraciones, herramientas, tokens y tiempo. |
| `responder` | Fija el motivo de salida. Si salió por un límite, añade un aviso determinista en lugar de pedir otra respuesta al LLM. |

## Límites y condiciones de salida

Se configuran por variables de entorno (`.env.example`) y se aplican por mensaje:

| Variable | Defecto | Límite |
|---|---|---|
| `AGENT_MAX_ITERATIONS` | 6 | Llamadas al LLM. |
| `AGENT_MAX_TOOL_CALLS` | 8 | Llamadas a herramientas. Si un turno pide más de las que caben, no se ejecuta ninguna de ese turno. |
| `AGENT_TOKEN_BUDGET` | 40 000 | Tokens totales del mensaje. |
| `AGENT_TIMEOUT_SECONDS` | 300 | Tiempo total. Se comprueba antes de cada llamada al LLM y tras ejecutar herramientas; no interrumpe una llamada en curso. Con un modelo local lento conviene subirlo. |
| `AGENT_LLM_RETRIES` | 1 | Reintentos por llamada al LLM ante fallos transitorios. |
| `AGENT_MAX_TOKENS` | 4 000 | Salida máxima de cada llamada al LLM (ya existía). |

| `motivo_fin` | Cuándo | Respuesta |
|---|---|---|
| `respuesta` | El LLM respondió sin pedir herramientas. | La del LLM, aunque se haya pasado del presupuesto de tokens en ese último turno. |
| `limite_iteraciones` | Se agotaron las llamadas al LLM. | Aviso explícito; los resultados obtenidos se muestran en `data.items`. |
| `limite_herramientas` | Se agotaron o se excederían las llamadas a herramientas. | Ídem. |
| `limite_tokens` | Se agotó el presupuesto de tokens. | Ídem. |
| `limite_tiempo` | Se agotó el tiempo. | Ídem. |
| `llamadas_repetidas` | El LLM repitió exactamente consultas ya hechas (bucle). | Ídem. |

El aviso dice qué límite se alcanzó, si hay resultados parciales y sugiere una pregunta más
concreta. Como red de seguridad, LangGraph corta el grafo a `3 × AGENT_MAX_ITERATIONS + 5`
pasos.

## Reintentos y errores

- Se reintentan solo los fallos **transitorios** del proveedor: tiempo de espera, conexión
  (`httpx.TransportError`, `ConnectionError`, `TimeoutError`) y respuestas HTTP 500, 502, 503 o
  504. La espera crece con cada intento (1 s, 2 s…).
- Un error no transitorio (por ejemplo, credenciales o cuota agotada) o los reintentos agotados
  propagan la excepción: `AgentService` responde «Agente no disponible» sin trazas y no
  persiste el intercambio.
- Las herramientas no se reintentan: `run_tool` ya convierte cualquier fallo en un resultado
  estructurado que el LLM debe comunicar al usuario.
- Cada ejecución registra en el log el motivo de salida, las iteraciones, las herramientas,
  los tokens y los reintentos, sin contenido del usuario.

## Pruebas

`backend/apps/assistant/tests/test_graph.py` usa modelos guionizados (`tests/fakes.py`), sin
API real:
- los nodos del grafo compilado coinciden con los especificados;
- el camino normal;
- cada límite y su aviso;
- la detección de bucles;
- reintentos acotados de fallos transitorios y ningún reintento de los demás;
- la lectura de los límites desde la configuración.
