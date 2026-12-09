# Evaluación de recuperación RAG (H20)

Evalúa el retriever de `buscar_politicas_inventario` sobre los documentos base
(`backend/apps/documents/base_documents/`) con el proveedor de embeddings `local` y el umbral
por defecto `RAG_MIN_SIMILARITY=0.12`. Las preguntas y los criterios viven en
`backend/apps/documents/tests/test_retrieval.py` y se ejecutan con `pytest`.

## Conjunto de evaluación

| # | Pregunta | Documento esperado | Top-1 | En top-3 (sin umbral) | En top-3 (umbral 0.12) |
|---|---|---|---|---|---|
| 1 | ¿Cuántos días antes de caducar se genera la alerta? | politica_caducidad | ✓ | ✓ | ✓ |
| 2 | ¿Qué severidad tiene una alerta de un lote que caduca hoy? | politica_caducidad | ✓ | ✓ | ✓ |
| 3 | ¿Qué hago con un lote caducado? | politica_caducidad | ✓ | ✓ | ✓ |
| 4 | ¿Se puede inferir la fecha de caducidad de un lote? | politica_caducidad | ✓ | ✓ | ✓ |
| 5 | ¿Qué es la rotación FEFO? | politica_caducidad | ✓ | ✓ | ✗ |
| 6 | ¿Qué significa cobertura de inventario? | definiciones_indicadores | ✓ | ✓ | ✓ |
| 7 | ¿Cómo se calcula el coeficiente de variación de la demanda? | definiciones_indicadores | ✓ | ✓ | ✓ |
| 8 | ¿Qué rangos tiene el riesgo de desabasto? | definiciones_indicadores | ✓ | ✓ | ✓ |
| 9 | Diferencia entre lead time declarado e histórico | definiciones_indicadores | ✓ | ✓ | ✓ |
| 10 | ¿Cómo se calcula el pronóstico de demanda? | definiciones_indicadores | ✓ | ✓ | ✓ |
| 11 | ¿Quién aprueba una orden de compra? | politicas_inventario | ✓ | ✓ | ✓ |
| 12 | ¿Qué periodo cubren los datos de ventas? | politicas_inventario | ✗ | ✓ | ✓ |
| 13 | ¿Cómo se atienden las alertas pendientes? | politicas_inventario | ✗ | ✓ | ✓ |
| 14 | ¿Quién puede cargar documentos al sistema? | politicas_inventario | ✓ | ✓ | ✓ |

## Resultados

| Métrica | Resultado | Mínimo exigido en las pruebas |
|---|---|---|
| Exactitud top-1 (sin umbral) | 12/14 = 86 % | 80 % |
| Recall@3 (sin umbral) | 14/14 = 100 % | todas las preguntas |
| Recall@3 con umbral 0.12 | 13/14 = 93 % | 85 % |
| Preguntas ajenas sin fragmentos | 2/2 («capital de Francia», «receta de pastel») | todas |

## Lectura

- `local` es léxico (raíces de palabras sin palabras vacías y bigramas): no reconoce
  sinónimos. La pregunta 5 queda bajo el umbral porque el fragmento que define FEFO es largo
  y comparte pocos términos con la pregunta; con un proveedor semántico (`ollama`, `gemini`)
  se espera mejor recuperación, pero el umbral debe recalibrarse con este mismo conjunto.
- Las preguntas 12 y 13 recuperan primero un fragmento de `politica_caducidad` que también
  habla de alertas; el documento esperado aparece en segundo lugar.
- Con el umbral, una pregunta ajena no recibe fragmentos y el agente debe decir que los
  documentos no cubren la pregunta en lugar de responder con conocimiento general.

## Calibración con `ollama` (`nomic-embed-text`)

Medida el 2026-12-09 con las mismas 14 preguntas y 8 preguntas ajenas (capital de Francia,
receta de pastel, clima, futbol, Python, chiste, precio del dólar, película). El modelo recibe
sus prefijos de tarea: `search_document:` al indexar y `search_query:` al buscar.

| Medida | Sin prefijos | Con prefijos |
|---|---|---|
| Exactitud top-1 (sin umbral) | 11/14 | 11/14 |
| Recall@3 (sin umbral) | 13/14 | 13/14 |
| Menor similitud de una pregunta relevante (top-3) | 0.619 | 0.670 |
| Mayor similitud de una pregunta ajena | 0.614 | 0.643 |

Con prefijos, **`RAG_MIN_SIMILARITY=0.66`** da recall@3 de 13/14 (93 %) y descarta las 8
preguntas ajenas; con 0.12 no descarta ninguna. Sin prefijos el mejor umbral era 0.62, con
recall@3 de 12/14 y un margen de solo 0.005.

- El margen sigue siendo estrecho (0.643 frente a 0.670): conviene revisarlo con más preguntas
  si se agregan documentos.
- «¿Qué rangos tiene el riesgo de desabasto?» queda fuera del top-3 con Ollama: el documento
  correcto aparece en el lugar 5.
- Tras cambiar de modelo o de prefijos hay que reindexar: los vectores no son comparables.

## Defensa contra instrucciones inyectadas

`apps/documents/tests/test_safety.py` y `apps/assistant/tests/test_rag_tool.py` comprueban que:

- frases de inyección en español e inglés (ignorar reglas, revelar el prompt, cambiar de rol,
  ejecutar SQL o borrar datos) y marcadores de rol (`<|im_start|>`, `<system>`, `[INST]`) se
  detectan y el fragmento llega marcado con `posible_instruccion: true`;
- los marcadores se sustituyen por `[marcador eliminado]` sin borrar el texto citado;
- los documentos base no se marcan (sin falsos positivos);
- el texto de un documento sólo viaja dentro del resultado JSON de la herramienta: el único
  mensaje de sistema que recibe el modelo es el prompt fijo;
- el agente sólo tiene herramientas de lectura.

Que el LLM real ignore el texto inyectado depende del modelo: se evalúa manualmente con el
documento de prueba de `test_rag_tool.py` al cambiar de proveedor.
