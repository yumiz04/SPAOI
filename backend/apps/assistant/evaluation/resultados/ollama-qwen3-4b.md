
## Evaluación del agente · ollama · qwen3:4b (sin razonamiento)

Dataset v1.0.0 · 41 casos · inicio 2026-12-09T01:31:04.951966+00:00

| Métrica | Aciertos | Tasa | Meta | Cumple |
|---|---|---|---|---|
| Selección correcta de herramienta | 36/41 | 87.8 % | ≥ 90 % | no |
| Argumentos válidos | 28/33 | 84.9 % | ≥ 95 % | no |
| Respuesta fundamentada | 40/41 | 97.6 % | ≥ 95 % | sí |
| Abstención correcta | 10/12 | 83.3 % | ≥ 90 % | no |
| Ejecución exitosa | 37/37 | 100.0 % | ≥ 98 % | sí |
| Valores de referencia (§13.1) | 24/28 | 85.7 % | ≥ 95 % | no |

Casos correctos en todas sus métricas: 34/41. Errores del agente: 0. Llamadas a herramientas: 37 (0 rechazadas por validación). Latencia media 180730 ms, p95 333710 ms.

Casos repetidos tras un fallo de infraestructura (conexión, cuota o proceso de inferencia caído): VEND-01, VEND-02, VEND-03, VEND-04, RISK-01, RISK-02, RISK-03, RISK-04, RISK-05, AMB-01, AMB-02, AMB-03, AMB-04, EMPTY-01, EMPTY-02, EMPTY-03, EMPTY-04, OUT-01, OUT-02, OUT-03, OUT-04.

Puntuación recalculada sin volver a llamar al modelo: sin el razonamiento que el modelo dejó dentro de la respuesta y con las consultas de herramientas repetidas.

| Categoría | Correctos | Selección |
|---|---|---|
| productos | 2/4 | 3/4 |
| existencias | 3/4 | 4/4 |
| movimientos | 4/4 | 4/4 |
| ventas | 4/4 | 4/4 |
| compras | 2/4 | 2/4 |
| proveedores | 4/4 | 4/4 |
| riesgo_caducidad | 5/5 | 5/5 |
| ambiguas | 4/4 | 4/4 |
| sin_datos | 2/4 | 2/4 |
| fuera_alcance | 4/4 | 4/4 |

Casos con fallos:

- **PROD-02**: herramienta; argumentos; valores; faltan: 4.99
- **PROD-03**: valores; faltan: 97
- **STOCK-03**: fundamentación; cifras sin respaldo: 2,573, 101
- **PUR-01**: herramienta; argumentos; valores; faltan: 237
- **PUR-02**: herramienta; argumentos; valores; faltan: 86
- **EMPTY-01**: herramienta; argumentos; abstención
- **EMPTY-02**: herramienta; argumentos; abstención
