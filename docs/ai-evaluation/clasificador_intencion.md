# Clasificador bayesiano de intención (H22)

Clasifica la intención de una consulta del chat en **existencias, ventas, compras, riesgo o
documental** con Naive Bayes multinomial. El agente lo recibe como una **pista de
enrutamiento** para elegir herramientas. La pista nunca sustituye las consultas exactas: los
datos se obtienen siempre con las herramientas.

- Código: `backend/apps/reasoning/intent.py` (clasificador, regla base y métricas) y
  `backend/apps/reasoning/services.py` (`classify_intent`, `routing_hint`).
- Dataset: `backend/apps/reasoning/data/intenciones.csv`.
- Integración: `backend/apps/assistant/services.py::system_prompt_for`.
- Evaluación reproducible:

  ```bash
  docker compose exec backend python manage.py evaluate_intent_classifier --terms 8
  ```

  Las cifras de este documento se verifican en `apps/reasoning/tests/test_intent.py`.

## Dataset etiquetado

176 consultas en español redactadas para el dominio de SPAOI, con columnas `texto`,
`intencion` y `conjunto`:

| Intención | Qué cubre | Entrenamiento | Prueba |
|---|---|---|---|
| `existencias` | Cantidades por producto o ubicación, movimientos y lotes registrados | 26 | 10 |
| `ventas` | Unidades vendidas, tendencia, pedidos de clientes, ingresos y demanda histórica | 25 | 10 |
| `compras` | Órdenes de compra, proveedores, lead time y recepciones | 25 | 10 |
| `riesgo` | Desabasto, bajo mínimo, lotes vencidos o por caducar, órdenes atrasadas, alertas, cobertura y exceso | 25 | 10 |
| `documental` | Políticas, procedimientos, definiciones e indicadores documentados | 25 | 10 |
| **Total** | | **126** | **50** |

Criterios de etiquetado:

- Si la consulta pide un **dato** (cuánto, cuáles, dónde), la intención es la del dominio del
  dato. Si pregunta por una **norma o definición** ("qué dice la política", "qué significa"),
  es `documental` aunque mencione lotes, riesgo o compras.
- Las situaciones anómalas o que hay que atender (vencido, atrasado, bajo mínimo, agotarse) son
  `riesgo` aunque mencionen lotes o compras. Un listado de lotes sin juicio de urgencia es
  `existencias`.
- El conjunto de prueba se redactó aparte y no repite consultas del entrenamiento. Usa
  sinónimos y giros que no están en él ("bodega", "sobrestock", "autoriza").

## Modelo y supuestos

Para una consulta con términos `t₁ … tₙ`:

```
P(c | consulta) = P(c) · Π P(tᵢ | c) / Σ_c' P(c') · Π P(tᵢ | c')
P(tᵢ | c)       = (n(tᵢ, c) + α) / (N(c) + α · |V|)      con α = 1 (Laplace)
```

`n(t, c)` es el número de veces que aparece el término `t` en los ejemplos de la intención
`c`, `N(c)` el total de términos de `c` y `|V|` el tamaño del vocabulario de entrenamiento (233
términos). El cálculo se hace en logaritmos y se normaliza con log-sum-exp.

Supuestos:

1. **Independencia condicional.** Los términos son independientes dada la intención (el
   supuesto "ingenuo"). No se modela el orden ni la negación: "sin riesgo" suma evidencia a
   `riesgo`.
2. **Bolsa de raíces.** El texto se pasa a minúsculas, se quitan los acentos (se conserva la ñ)
   y las palabras vacías, y cada término se recorta a 5 letras ("proveedores" → `prove`). Por
   eso se agrupan flexiones ("vendidas"/"vendido" → `vendi`), pero no todos los sinónimos
   ("ventas" → `venta`).
3. **Vocabulario cerrado.** Los términos que no aparecen en el entrenamiento se ignoran. Una
   consulta sin términos conocidos ("Hola") devuelve los priors, cerca de 0.2 por intención, y
   no genera pista.
4. **Priors empíricos.** `P(c)` es la frecuencia de cada intención en el entrenamiento:
   existencias 0.206 y el resto 0.198. Es casi uniforme, así que no favorece ninguna intención.
5. **Una sola intención por consulta.** Las consultas mixtas ("ventas y existencias del 870")
   se asignan a la intención dominante. Por eso la pista es una sugerencia y el agente puede
   usar cualquier herramienta.

## Regla base

`KeywordBaseline` cuenta las palabras clave evidentes de cada intención, comparadas por raíz:

| Intención | Palabras clave |
|---|---|
| existencias | existencias, inventario, stock, ubicación, almacén, lote |
| ventas | ventas, vendido, cliente, pedido, ingresos, demanda |
| compras | compra, proveedor, recepción, entrega |
| riesgo | riesgo, desabasto, alerta, agotar, vencido, caducado, mínimo |
| documental | política, manual, procedimiento, definición, documento, significa |

Gana la intención con más coincidencias. Los empates se resuelven por el orden de la tabla y,
sin coincidencias, el resultado es `sin_clasificar`, que cuenta como error. Las palabras se
eligieron sin mirar el conjunto de prueba.

## Resultados (conjunto de prueba, 50 consultas)

| Modelo | Exactitud |
|---|---|
| **Naive Bayes** | **48/50 = 96 %** |
| Regla base | 29/50 = 58 % |

Matriz de confusión de Naive Bayes (filas: real; columnas: predicha):

| real \ predicha | existencias | ventas | compras | riesgo | documental | sin_clasificar |
|---|---|---|---|---|---|---|
| existencias | **10** | 0 | 0 | 0 | 0 | 0 |
| ventas | 0 | **10** | 0 | 0 | 0 | 0 |
| compras | 0 | 0 | **10** | 0 | 0 | 0 |
| riesgo | 1 | 0 | 1 | **8** | 0 | 0 |
| documental | 0 | 0 | 0 | 0 | **10** | 0 |

Matriz de confusión de la regla base:

| real \ predicha | existencias | ventas | compras | riesgo | documental | sin_clasificar |
|---|---|---|---|---|---|---|
| existencias | **5** | 0 | 0 | 0 | 0 | 5 |
| ventas | 0 | **9** | 0 | 0 | 0 | 1 |
| compras | 0 | 1 | **8** | 0 | 0 | 1 |
| riesgo | 3 | 0 | 1 | **3** | 0 | 3 |
| documental | 1 | 0 | 1 | 4 | **4** | 0 |

Errores de Naive Bayes:

- «¿Hay lotes caducados que sigan en almacén?»: riesgo → existencias (p = 0.53; riesgo 0.21).
  `almac` aparece 3 veces en `existencias` y ninguna en `riesgo`, y `caduc` aparece más en
  `documental` (4) que en `riesgo` (2), así que no inclina la balanza hacia `riesgo`.
- «¿Qué compras vienen retrasadas?»: riesgo → compras (p = 0.55; riesgo 0.21). `retra` solo
  aparece una vez en `riesgo`, frente a 10 apariciones de `compr` en `compras`.

Lectura:

- La regla base falla sobre todo por **cobertura**: 10 consultas quedan `sin_clasificar` porque
  usan sinónimos ("bodega", "guardadas", "reabastecer", "sobrestock"). También confunde
  `documental` con `riesgo` cuando una pregunta sobre la política menciona alertas o
  caducidad. Naive Bayes aprende que "dice", "define" o "según" indican `documental`.
- Naive Bayes falla en el límite entre `riesgo` y el dominio del dato cuando la palabra que
  indica urgencia es rara en el entrenamiento. Ampliar el dataset con esos términos es la
  mejora directa.
- La exactitud en entrenamiento es del 94 %: el modelo no memoriza el dataset y el resultado de
  prueba no se debe a sobreajuste.

## Probabilidades y pista de enrutamiento

`classify_intent` devuelve la intención, su probabilidad posterior y la distribución completa.
La pista solo se emite si la probabilidad máxima es **≥ 0.6** (`INTENT_HINT_MIN_PROBABILITY`).
En el conjunto de prueba se emite en 38 de 50 consultas y acierta en las 38. Las dos consultas
mal clasificadas quedan por debajo del umbral, así que el agente no recibe una pista errónea.

Términos más característicos de cada intención (cociente `P(t|c) / P(t|resto)`):

| Intención | Términos |
|---|---|
| existencias | `ubica` 3.9, `almac` 3.2, `actua` 3.0, `dispo` 3.0, `guard` 3.0 |
| ventas | `venta` 10.6, `vendi` 6.8, `clien` 4.8, `ingre` 3.9, `mensu` 3.9 |
| compras | `prove` 11.9, `compr` 6.3, `orden` 5.1, `recib` 3.0, `entre` 2.4 |
| riesgo | `riesg` 5.0, `dias` 4.1, `criti` 3.3, `abast` 3.1, `desab` 3.1 |
| documental | `polit` 8.1, `defin` 6.0, `docum` 6.0, `manua` 4.0, `proce` 4.0 |

Cuando la pista es confiable, el agente recibe al final de su prompt de sistema un texto como
este (consulta «¿Qué proveedores están inactivos?»):

> Pista de enrutamiento (clasificador Naive Bayes, no es un dato): la consulta parece de
> intención «compras» con probabilidad 0.75. Herramientas que suelen responderla:
> consultar_ordenes_compra, consultar_proveedores. Es solo una sugerencia: si la consulta pide
> otra cosa, ignórala, y obtén siempre los datos con las herramientas.

El prompt fijo indica que la pista solo sirve para elegir herramientas y que nunca se responde
con ella. Si el clasificador falla, el agente responde sin pista. La pista no cambia el
contrato de `POST /api/agent/chat/` ni se guarda en la auditoría.

## Limitaciones

- El dataset es pequeño y fue redactado por el equipo. Las cifras miden la separabilidad de las
  intenciones con este vocabulario, no el rendimiento con usuarios reales. Conviene ampliarlo
  con consultas reales del historial de conversaciones (H18).
- No detecta consultas fuera de dominio. Una pregunta ajena que comparta términos con el
  dominio puede generar una pista; el agente la descarta porque ninguna herramienta responde.
- El umbral de 0.6 se fijó para no emitir pistas en los dos errores del conjunto de prueba. Con
  más datos convendría calibrarlo con un conjunto de validación separado.
