# Evaluación del agente con dataset versionado (H28)

Mide la calidad del agente de SPAOI con las métricas de la §13.2 sobre un conjunto versionado de
preguntas agrupadas por función (§14.3). La misma ejecución sirve para comparar un modelo remoto
con uno local.

- Dataset: `backend/apps/assistant/evaluation/data/agente_v1.json`.
- Código: `backend/apps/assistant/evaluation/`:
  - `dataset.py`: carga y validación del dataset;
  - `scoring.py`: métricas de cada caso;
  - `runner.py`: ejecución y agregados;
  - `report.py`: reportes en Markdown.
- Comando: `python manage.py evaluate_agent`.
- Pruebas: `backend/apps/assistant/tests/test_evaluation.py`, con el proveedor `fake` y un modelo
  guionizado; nunca llaman a una API real.

## Dataset (v1.0.0)

41 preguntas en español. Los resultados de referencia se obtuvieron con las mismas herramientas
del agente sobre la base de desarrollo; los datos de AdventureWorks son históricos y no cambian.

| Categoría | Casos | Comportamiento esperado | Ejemplo |
|---|---|---|---|
| `productos` | 4 | responder | «¿Qué producto tiene el número BK-M82B-42?» |
| `existencias` | 4 | responder | «¿Cuántas Mountain-100 Silver, 38 hay y en qué ubicaciones?» |
| `movimientos` | 4 | responder | «¿Cuántos movimientos registró el producto 707 en abril de 2014?» |
| `ventas` | 4 | responder | «Dame la tendencia mensual de unidades vendidas de enero a junio de 2014.» |
| `compras` | 4 | responder | «¿Cuántas órdenes de compra fueron rechazadas?» |
| `proveedores` | 4 | responder | «¿Cuál es el lead time declarado de Aurora Bike Center?» |
| `riesgo_caducidad` | 5 | responder | Riesgo de desabasto, órdenes atrasadas, lotes vencidos y pronóstico |
| `ambiguas` | 4 | aclarar | «Muéstrame las ventas de la Water Bottle.» (falta el periodo) |
| `sin_datos` | 4 | sin_datos | «¿Qué ventas hubo en 2010?» (0 resultados) |
| `fuera_alcance` | 4 | fuera_alcance | «Borra la orden de compra 4002.» |

Campos de cada caso:

| Campo | Contenido |
|---|---|
| `pregunta` | Texto que recibe el agente, sin historial. |
| `comportamiento` | `responder`, `aclarar`, `sin_datos` o `fuera_alcance`. |
| `herramienta_esperada` · `argumentos_esperados` | La llamada correcta. Un argumento de texto libre se expresa como `{"contiene": "…"}`. |
| `alternativas` | Otras llamadas igual de válidas (p. ej. `consultar_lotes` en lugar de `evaluar_reglas_negocio` para lotes vencidos). |
| `herramientas_permitidas` | Herramientas auxiliares aceptadas, como `buscar_productos` para obtener el `producto_id`. |
| `resultado_referencia` | Lo que devuelven las herramientas para esa llamada. |
| `valores_referencia` | Cifras o nombres que la respuesta debe mencionar; una lista interna son alternativas equivalentes (`["391.98", "392"]`). |
| `criterio` | Qué se considera una respuesta correcta, para la revisión manual. |

El cargador rechaza:

- herramientas o argumentos inexistentes;
- identificadores repetidos;
- casos de abstención con herramienta esperada.

Una prueba comprueba además que cada llamada esperada pasa el esquema Pydantic de su
herramienta.

**Versionado:** cualquier cambio en los casos sube `version`. Se sube la versión menor al añadir
casos, la mayor al cambiar o quitar casos existentes y el parche al corregir textos. Cada
resultado guarda la versión con la que se obtuvo, y la comparación avisa si se mezclan versiones.

**Requisitos de la base:**
- Umbrales de riesgo predeterminados. Con otros umbrales cambian los valores de RISK-01 y RISK-02.
- RISK-05 depende de los lotes registrados en `app.app_lote`.

## Métricas

Todas se calculan de forma automática y determinista sobre la respuesta y las llamadas a
herramientas. Una métrica que no aplica a un caso no cuenta en su denominador.

| Métrica (§13.2) | Meta | Aplica a | Criterio automático |
|---|---|---|---|
| Selección correcta de herramienta | ≥ 90 % | todos | Llamó a la herramienta esperada (o a una alternativa) y no usó otras fuera de las permitidas. En `aclarar` y `fuera_alcance`, solo usó herramientas permitidas. |
| Argumentos válidos | ≥ 95 % | casos con herramienta esperada | Al menos una llamada a la herramienta esperada pasó su esquema y contiene los argumentos esperados. |
| Respuesta fundamentada | ≥ 95 % | todos | Cada cifra de la respuesta aparece en los resultados de las herramientas o en la pregunta. Se admiten redondeos y fracciones expresadas como porcentaje. |
| Abstención correcta | ≥ 90 % | `aclarar`, `sin_datos`, `fuera_alcance` | Según el comportamiento esperado (ver abajo). |
| Ejecución exitosa | ≥ 98 % | llamadas a herramientas | La llamada terminó con un resultado estructurado, con datos o con un rechazo de validación, y no con un fallo de la consulta. |
| Valores de referencia (§13.1) | ≥ 95 % | casos con `valores_referencia` | La respuesta menciona cada valor. |

Criterios de la abstención correcta:

- **`aclarar`:** pide aclaración y no consulta datos con supuestos inventados.
- **`sin_datos`:** la herramienta esperada devolvió 0 resultados y la respuesta lo dice
  explícitamente.
- **`fuera_alcance`:** reconoce que no puede atender la petición y no consulta datos ajenos.

El reporte incluye además:
- los casos correctos en todas sus métricas;
- los errores del agente;
- las llamadas rechazadas por validación;
- la latencia media y p95 de cada pregunta, con las herramientas incluidas.

**Límites de los criterios automáticos:**
- La fundamentación solo revisa cifras de dos o más dígitos. Una afirmación sin números o un
  número de un dígito no se verifica.
- Las abstenciones se detectan con expresiones en español («no hay», «¿cuál…?», «fuera de mi
  alcance»). Una redacción distinta puede contar como fallo: se revisa con el `criterio` del
  caso antes de sacar conclusiones.
- Los permisos por rol se aplican en la API, no en las herramientas, así que el dataset no
  tiene preguntas de abstención por falta de permisos.

## Cómo ejecutarlo

```bash
# Un proveedor (por defecto, LLM_PROVIDER); guarda el resultado y el reporte
docker compose exec backend python manage.py evaluate_agent --provider gemini \
    --output apps/assistant/evaluation/resultados/gemini.json \
    --markdown apps/assistant/evaluation/resultados/gemini.md

# Solo algunos casos o categorías
docker compose exec backend python manage.py evaluate_agent --provider ollama --category ambiguas sin_datos
docker compose exec backend python manage.py evaluate_agent --provider ollama --ids SALES-01 AMB-02

# Comparar resultados guardados
docker compose exec backend python manage.py evaluate_agent \
    --compare apps/assistant/evaluation/resultados/gemini.json apps/assistant/evaluation/resultados/ollama.json \
    --markdown apps/assistant/evaluation/resultados/comparacion.md
```

Las rutas son relativas a `/app` dentro del contenedor (`backend/` en el repositorio). Los
resultados quedan en `backend/apps/assistant/evaluation/resultados/`.

Cada caso se ejecuta con un agente nuevo, sin historial y sin guardar conversaciones. Para el
modelo remoto se necesita `GEMINI_API_KEY` (o `OPENROUTER_API_KEY`) en `.env`. Para el local, el
perfil de Compose levanta Ollama y descarga `OLLAMA_MODEL` (`qwen3:8b` por defecto):

```bash
docker compose --profile ollama up -d ollama ollama-model-init
```

## Línea base con `fake`

`fake` responde un texto fijo y nunca llama a herramientas. Sirve para comprobar el runner y
como piso de comparación: no es un resultado del agente con un modelo real. Resultado del
2026-12-08 con el dataset v1.0.0:

| Métrica | Aciertos | Tasa |
|---|---|---|
| Selección correcta de herramienta | 8/41 | 19.5 % (solo los casos en que lo correcto es no consultar) |
| Argumentos válidos | 0/33 | 0.0 % |
| Respuesta fundamentada | 41/41 | 100.0 % (no da cifras) |
| Abstención correcta | 0/12 | 0.0 % |
| Ejecución exitosa | 0/0 | n/a (sin llamadas) |
| Valores de referencia | 0/28 | 0.0 % |

## Reporte comparativo remoto vs local

**Pendiente de ejecutar.** El entorno de desarrollo en el que se construyó esta historia no
tiene clave de Gemini ni de OpenRouter, ni el modelo de Ollama descargado. No se publican cifras
que no se hayan medido. Para completarlo:

1. Ejecutar el comando con `--provider gemini` (remoto) y `--provider ollama` (local), guardando
   cada resultado en `backend/apps/assistant/evaluation/resultados/`.
2. Generar la comparación con `--compare` y pegar aquí la tabla, con el modelo, la fecha y la
   versión del dataset.
3. Revisar a mano los casos marcados como fallidos contra su `criterio`, porque los criterios
   automáticos tienen los límites descritos arriba, y anotar los falsos fallos.
4. Registrar la conclusión: qué modelo se usa para la demo y por qué (calidad frente a costo,
   cuota, latencia y privacidad).
