# Reglas de negocio (H21)

El motor de reglas (`backend/apps/reasoning`) detecta situaciones anómalas a partir de los
datos de AdventureWorks y del esquema `app`. Sus resultados son **hallazgos**: cálculos de
apoyo con severidad, mensaje y datos de contexto. No modifican existencias, lotes ni órdenes y
no sustituyen la decisión humana.

## Componentes

| Pieza | Archivo | Responsabilidad |
|---|---|---|
| Motor | `apps/reasoning/engine.py` | `RuleContext` (fecha de referencia y filtros), `Rule`, `Finding` y `RuleEngine`: registro de reglas con códigos únicos, evaluación y orden de los hallazgos. Si una regla falla, las demás se evalúan igual y el resultado de esa regla lleva un `error` sin detalles internos (el detalle va al log). |
| Reglas | `apps/reasoning/rules.py` | Una función por regla. Lee con los selectores de su dominio y traduce las filas a hallazgos. No usa el ORM ni SQL directamente. |
| Servicio | `apps/reasoning/services.py` | `evaluate_rules(...)`: punto de entrada único para la API y para el agente. Fija la fecha de referencia (hoy por defecto), aplica los filtros, filtra por severidad y devuelve un resumen por regla. `list_rules()` expone el catálogo. |
| API | `apps/reasoning/views.py` | `GET /api/rules/` y `GET /api/rules/findings/` (ver `docs/api/contrato_api.md`). |
| Agente | `apps/assistant/tools/operational.py` | Herramienta de lectura `evaluar_reglas_negocio`, que llama al mismo servicio. |

Selectores nuevos que usan las reglas:

- `apps/lots/selectors.py::expired_lots_with_stock`
- `apps/inventory/selectors.py::products_below_safety_stock`
- `apps/purchasing/selectors.py::overdue_purchase_order_lines`

## Fecha de referencia

Las comparaciones con fechas se hacen contra el **día de referencia** (`fecha_referencia`,
por defecto el día actual en la zona horaria del proyecto). Los datos de AdventureWorks son
históricos (2011–2014): con la fecha de hoy, cualquier orden pendiente aparece con años de
atraso. Para reproducir un corte histórico se indica la fecha explícitamente.

## Severidades

`critica` > `alta` > `media` > `baja`. Los hallazgos se ordenan por severidad, luego por
código de regla y luego por identificador de la entidad. Los umbrales siguientes son
parámetros del prototipo y pueden ajustarse en `rules.py`.

## Reglas

### `lote_vencido` — Lote vencido

- **Entidad:** lote (`app.app_lote`).
- **Condición:** `cantidad > 0` y `fecha_caducidad` anterior al inicio del día de referencia.
- **No aplica:** lotes sin fecha de caducidad (nunca se infiere), lotes con cantidad 0 y lotes
  que caducan el mismo día de referencia (aún no han vencido). Es el mismo límite que usa el
  estado `caducado` de H11.
- **Severidad:** siempre `critica`.
- **Filtros:** producto y ubicación.
- **Datos:** `codigo_lote`, `fecha_caducidad`, `dias_vencido`, `cantidad`.

### `existencia_bajo_minimo` — Existencia bajo mínimo

- **Entidad:** producto (`production.product` y `production.productinventory`).
- **Condición:** la existencia total del producto (suma de todas sus ubicaciones) es menor que
  su nivel de seguridad (`safetystocklevel`).
- **No aplica:** productos sin ninguna fila de inventario, porque no hay dato de existencia (no
  se interpreta como existencia cero).
- **Severidad:** `critica` si la existencia total es 0; `alta` en otro caso.
- **Filtros:** producto. No se acota por ubicación porque el mínimo es del producto.
- **Fecha:** compara la existencia actual; no depende del día de referencia porque
  `productinventory` no tiene histórico.
- **Datos:** `producto`, `existencia_total`, `nivel_seguridad`, `faltante`, `punto_reorden`.

### `orden_compra_atrasada` — Orden de compra atrasada

- **Entidad:** línea de orden de compra (`purchasing.purchaseorderdetail` con su cabecera).
- **Condición:** la orden está en estado 1 (pendiente) o 2 (aprobada), la fecha de entrega de
  la línea (`duedate`) es anterior al inicio del día de referencia y la cantidad recibida es
  menor que la ordenada.
- **No aplica:** órdenes rechazadas (3) o completas (4), líneas recibidas por completo y líneas
  cuya entrega vence el mismo día de referencia o después.
- **Severidad:** `alta` con más de 30 días de atraso; `media` en otro caso.
- **Filtros:** producto. No se acota por ubicación porque las órdenes no tienen ubicación.
- **Datos:** `orden_compra_id`, `estado`, `proveedor`, `producto`, `fecha_entrega`,
  `dias_atraso`, `cantidad_ordenada`, `cantidad_recibida`, `cantidad_pendiente`.

## Filtro por ubicación

Con `location_id` solo se evalúan las reglas que pueden acotarse por ubicación (hoy,
`lote_vencido`). Las demás se omiten y la respuesta lo explica en `notas`, en lugar de
devolver hallazgos que no corresponden al filtro.

## Añadir una regla

1. Si hace falta, crear un selector en la app de dominio con filtros parametrizados.
2. Escribir la función de evaluación en `rules.py` y registrarla en `RULES` con su código,
   descripción, criterio de severidad, entidad y si filtra por ubicación.
3. Si el agente debe poder pedirla por nombre, añadir el código al `Literal` de
   `EvaluarReglasArgs` (`apps/assistant/tools/schemas.py`).
4. Añadir pruebas en `apps/reasoning/tests/test_rules.py` y documentarla aquí.

## Fuera de alcance

El motor no persiste alertas en `app.app_alerta` ni envía notificaciones: generar alertas de
stock bajo, desabasto o exceso a partir de los hallazgos queda pendiente. Tampoco calcula
riesgo difuso (H22) ni pronósticos.
