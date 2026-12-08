# Riesgo de desabasto con lógica difusa (H23)

Estima el riesgo de desabasto de cada par producto–ubicación con un sistema de inferencia
difusa (especificación §8). El resultado es un **cálculo de apoyo**: no es un dato registrado
ni ejecuta compras, y debe validarse antes de actuar.

- Código: `backend/apps/risk/fuzzy.py` (funciones de pertenencia, reglas, inferencia y
  defuzzificación con scikit-fuzzy) y `backend/apps/risk/services.py` (cálculo de entradas,
  salida explicable y persistencia).
- API: `GET /api/risks/` y `POST /api/risks/evaluate/` (ver `docs/api/contrato_api.md`).
- Agente: herramienta `evaluar_riesgo_desabasto` (calcula sin guardar).
- Comando:

  ```bash
  docker compose exec backend python manage.py evaluate_stockout_risk            # guarda
  docker compose exec backend python manage.py evaluate_stockout_risk --dry-run  # solo muestra
  # opciones: --date AAAA-MM-DD --product ID --location ID
  ```

- Pruebas: `apps/risk/tests/test_fuzzy.py` (escenarios §13.3), `test_risk_services.py` y
  `test_risk_api.py`.

## Variables de entrada

La demanda se mide en una ventana de **12 semanas (84 días)** que termina en la fecha de
referencia. Por defecto, la fecha de referencia es el último día con ventas (2014-06-30 en
AdventureWorks), porque los datos son históricos.

| Variable | Cálculo | Fuente |
|---|---|---|
| Cobertura (días) | existencia de la ubicación / demanda diaria promedio del producto | `production.productinventory`, `sales.salesorderdetail` |
| Tiempo de entrega (días) | promedio de `averageleadtime` de los proveedores del producto; si no tiene y es fabricado (`makeflag`), sus `daystomanufacture` | `purchasing.productvendor`, `production.product` |
| Variabilidad (CV) | desviación estándar poblacional / media de las ventas semanales | `sales.salesorderdetail` |

Casos indefinidos (§8.2):

- **Sin ventas en la ventana** (demanda media 0): la cobertura es indefinida y el CV no está
  disponible. La fila **no se evalúa** y su `datos_faltantes` lo explica; nunca se usa
  infinito.
- **Sin tiempo de entrega** (sin proveedor y no fabricado): tampoco se evalúa.
- **Valores fuera del universo** (cobertura > 180 días, tiempo de entrega > 120 días,
  CV > 3): se evalúan como el máximo y se añade una nota.

**Supuesto:** las ventas de AdventureWorks no tienen ubicación. La cobertura compara la
existencia de cada ubicación con la demanda total del producto, lo que es conservador
(sobreestima el riesgo de ubicaciones con poca existencia). La herramienta y el detalle lo
advierten.

## Funciones de pertenencia

Los umbrales se leen de la configuración activa (`app.app_configuracion_riesgo`). Por
defecto, cobertura crítica `c = 7`, cobertura baja `b = 30` y variabilidad alta `v = 1.0`.

| Variable | Término | Forma | Parámetros |
|---|---|---|---|
| Cobertura (0–180) | baja | trapecio | `[0, 0, c, b]` |
| | media | triángulo | `[c, b, min(2b, 180)]` |
| | alta | trapecio | `[b, 2b, 180, 180]` |
| Tiempo de entrega (0–120) | corto | trapecio | `[0, 0, 5, 17]` |
| | medio | triángulo | `[5, 17, 35]` |
| | largo | trapecio | `[17, 35, 120, 120]` |
| Variabilidad (0–3) | baja | trapecio | `[0, 0, 0.3v, 0.6v]` |
| | media | triángulo | `[0.3v, 0.6v, v]` |
| | alta | trapecio | `[0.6v, v, 3, 3]` |
| Riesgo (0–100) | muy_bajo | triángulo | `[0, 10, 20]` |
| | bajo | triángulo | `[15, 25, 35]` |
| | medio | triángulo | `[40, 50, 60]` |
| | alto | triángulo | `[65, 75, 85]` |
| | muy_alto | triángulo | `[80, 90, 100]` |

Las particiones de entrada son de Ruspini: en cada punto las pertenencias suman 1. Los
términos de salida son triángulos simétricos de igual área.

## Base de reglas

La §8.4 define siete reglas (la de cobertura baja, tiempo medio y variabilidad "media o alta"
se separa en dos). Para que toda combinación tenga respuesta, la base se completa a las
**27 combinaciones** con un esquema de puntos que reproduce exactamente las reglas de la
especificación:

- Cobertura: baja 4, media 2, alta 0. Tiempo de entrega: largo 2, medio 1, corto 0.
  Variabilidad: alta 2, media 1, baja 0.
- Suma de puntos → riesgo: 0 muy bajo; 1–2 bajo; 3–4 medio; 5–7 alto; 8 muy alto.

La cobertura pesa el doble porque es la variable que más mide la urgencia del desabasto.

| Cobertura | Tiempo de entrega | Variabilidad | Puntos | Riesgo | §8.4 |
|---|---|---|---|---|---|
| baja | corto | baja | 4 | medio | sí |
| baja | corto | media | 5 | alto | |
| baja | corto | alta | 6 | alto | |
| baja | medio | baja | 5 | alto | |
| baja | medio | media | 6 | alto | sí |
| baja | medio | alta | 7 | alto | sí |
| baja | largo | baja | 6 | alto | |
| baja | largo | media | 7 | alto | |
| baja | largo | alta | 8 | muy_alto | sí |
| media | corto | baja | 2 | bajo | sí |
| media | corto | media | 3 | medio | |
| media | corto | alta | 4 | medio | |
| media | medio | baja | 3 | medio | |
| media | medio | media | 4 | medio | |
| media | medio | alta | 5 | alto | |
| media | largo | baja | 4 | medio | |
| media | largo | media | 5 | alto | |
| media | largo | alta | 6 | alto | sí |
| alta | corto | baja | 0 | muy_bajo | sí |
| alta | corto | media | 1 | bajo | |
| alta | corto | alta | 2 | bajo | |
| alta | medio | baja | 1 | bajo | |
| alta | medio | media | 2 | bajo | |
| alta | medio | alta | 3 | medio | |
| alta | largo | baja | 2 | bajo | |
| alta | largo | media | 3 | medio | |
| alta | largo | alta | 4 | medio | sí |

## Inferencia y defuzzificación

Se usa inferencia **suma-producto** con primitivas de scikit-fuzzy (`trimf`, `trapmf`,
`interp_membership` y `defuzz` por centroide):

1. Fuerza de cada regla = producto de los grados de sus tres antecedentes.
2. Implicación por escalado: cada término de salida se multiplica por la suma de las
   fuerzas de sus reglas.
3. Agregación por suma de las curvas escaladas.
4. Defuzzificación por centroide sobre 401 puntos de 0 a 100; el score se redondea a 2
   decimales.

Nivel (§8.3): 0–34 bajo, 35–69 medio, 70–100 alto.

**Por qué no Mamdani min–max.** Con mínimo, máximo y centroide (lo predeterminado de
`skfuzzy.control`) el score bajaba hasta 1.58 puntos al empeorar una entrada, lo que viola la
monotonía de §13.3. Con particiones de Ruspini, producto y salidas de igual área, la suma-
producto equivale a una interpolación multilineal de los centros de las reglas, así que la
monotonía queda garantizada por construcción.

## Salida explicable (§8.5)

Cada evaluación incluye score, nivel, variables (existencia, demanda diaria, ventas
semanales, cobertura, tiempo de entrega y su fuente, número de proveedores, CV), grados de
pertenencia, reglas activadas con su activación (de mayor a menor, marcando las de la
especificación), datos faltantes, notas y fecha. Con `persist` se guarda en
`app.app_evaluacion_riesgo` (`explicacion` en texto y el resto en `detalle`, junto con la
fecha de referencia, la ventana y los umbrales usados).

## Escenarios de evaluación (§13.3)

Verificados en `apps/risk/tests/test_fuzzy.py`:

| Criterio | Escenario | Resultado |
|---|---|---|
| Consistencia con §8.4 | Las 8 reglas de la especificación en valores puros (cobertura 3/30/120, tiempo 2/17/60, CV 0.1/0.6/2.0) | Nivel esperado en los 8; solo se activa la regla de la especificación |
| Extremos | (0, 120, 3) y (180, 0, 0) | 90 y 10 |
| Monotonía | Malla de 10 coberturas × 10 tiempos × 8 CV | 0 violaciones: el riesgo nunca baja al subir tiempo o CV ni sube al subir cobertura |
| Sensibilidad | Desde (30, 17, 0.6) = 50: cobertura 3→120, tiempo 2→60, CV 0.1→2.0 | Variación de 50, 25 y 25 puntos: la cobertura es la variable más influyente |
| Continuidad | +1 día de cobertura o tiempo, +0.05 de CV en toda la malla | Cambio ≤ 5 puntos |
| Consistencia | Mismas entradas en llamadas e instancias distintas | Resultado idéntico |
| Explicabilidad | Particiones y activaciones | Pertenencias y activaciones suman 1 |
| Configuración | Umbrales 15/60 frente a 7/30 | Mayor riesgo con la configuración más estricta |
| Cobertura de combinaciones | Base de reglas | 27 de 27 combinaciones |

## Resultados con AdventureWorks

Con la fecha de referencia 2014-06-30 y los umbrales por defecto, la evaluación completa
tarda unos 0.3 s (≈ 0.24 ms por inferencia):

| Resultado | Filas |
|---|---|
| Riesgo alto | 12 |
| Riesgo medio | 96 |
| Riesgo bajo | 173 |
| No evaluadas (sin ventas en la ventana) | 788 |

La demanda semanal de AdventureWorks es muy irregular (CV con cuartiles 1.8 / 2.6 / 3.3), así
que casi todos los productos vendidos caen en variabilidad alta. El umbral `variabilidad_alta`
puede ajustarse en la configuración de riesgo si se quiere distinguir mejor entre ellos.
