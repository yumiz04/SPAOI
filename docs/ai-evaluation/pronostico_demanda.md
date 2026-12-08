# Pronóstico de demanda por promedio móvil (H24)

Estimación sencilla de la demanda futura por producto, como **apoyo exploratorio**
(especificación §9). Es un pronóstico: nunca se presenta como dato histórico ni como decisión
de compra.

- Código: `backend/apps/forecasting/methods.py` (métodos y métricas, sin acceso a datos) y
  `backend/apps/forecasting/services.py` (serie mensual, exclusiones, evaluación y
  persistencia).
- API: `GET /api/forecasts/` (ver `docs/api/contrato_api.md`).
- Agente: herramienta `consultar_pronostico` (calcula sin guardar).
- Comandos:

  ```bash
  docker compose exec backend python manage.py generate_forecasts             # guarda
  docker compose exec backend python manage.py generate_forecasts --dry-run   # solo muestra
  # opciones: --method promedio_movil|ingenuo --window N --horizon DÍAS --date AAAA-MM-DD
  #           --product ID --holdout N
  docker compose exec backend python manage.py evaluate_forecasts --holdout 3 --windows 2,3,6
  ```

- Pruebas: `apps/forecasting/tests/`.

## Métodos

| Método | Estimación | Parámetro |
|---|---|---|
| `promedio_movil` | Unidades de los últimos `ventana` meses / días de esos meses | `ventana` 1–24 meses (3 por defecto) |
| `ingenuo` | Unidades del último mes / días del mes | — |

El resultado es una **demanda diaria**. La demanda estimada es demanda diaria × horizonte en
días (30 por defecto, máximo 180). Así el horizonte se expresa en días aunque los meses tengan
distinta duración. Se guarda el método, la ventana, el horizonte, la fecha de generación y la
fecha de corte.

## Periodo y tratamiento de los datos

**Periodo mensual.** La §9 recomienda empezar con periodos semanales o diarios según la
densidad de los datos. En AdventureWorks, los distribuidores piden una vez al mes (o cada dos
meses en 2014), así que la serie semanal alterna picos y semanas casi vacías. En semanas, el
error depende de si la semana de pedido cae en el periodo reservado. El ingenuo semanal tuvo
un WAPE de 0.98, 12.2 y 0.73 con 4, 8 y 12 semanas reservadas, y el promedio de 8 semanas
4.10, 3.38 y 1.58. En meses, el error es estable (tablas de abajo).

**Fecha de corte.** Por defecto es el último día con ventas (2014-06-30), porque los datos son
de 2011–2014. Solo se usan meses completos: si la fecha de corte no es fin de mes, ese mes se
descarta.

**Falta de registro frente a demanda cero** (§9):

- El historial de cada producto empieza en su primer mes con ventas. Los meses anteriores no
  son demanda 0.
- Un mes sin **ningún** pedido en toda la base se considera sin registro y se omite (con una
  nota). En la base completa no hay ninguno entre 2011-05 y 2014-06.
- Un mes con pedidos registrados pero sin ventas del producto cuenta como demanda 0.

**Exclusiones**, que se reportan con su motivo:

- Productos descontinuados (`sellenddate` o `discontinueddate` anterior o igual al corte).
- Historial menor que la ventana.
- Productos sin ventas.

**Sin ubicación.** Las ventas de AdventureWorks no registran ubicación, así que el pronóstico
es por producto y se guarda con `location_id` nulo.

## Evaluación

Conjunto temporal reservado de **origen fijo** (§13.4): se reservan los últimos `H` meses y se
estima con los meses anteriores, sin ver el periodo evaluado. Cada mes reservado se compara con
demanda diaria × días del mes.

- **MAE**: error absoluto medio en unidades por mes.
- **RMSE**: raíz del error cuadrático medio; penaliza los errores grandes.
- **WAPE**: Σ|error| / Σ demanda real. Es nulo si la demanda real fue 0.
- **MAPE** no se usa: muchos meses tienen demanda 0 o cercana a 0.

Cada pronóstico guarda su propia evaluación frente al ingenuo (`supera_ingenuo`). Si el
historial no alcanza, la evaluación queda nula y se añade una nota.
`evaluate_forecasts` compara los métodos sobre los **mismos productos**: los que tienen al
menos tantos meses de entrenamiento como la ventana más grande. Los errores se agregan sobre
todos los pares producto–mes.

### Resultados con AdventureWorks

Corte 2014-06-30, 266 productos.

3 meses reservados (2014-04 a 2014-06):

| Método | Ventana | MAE | RMSE | WAPE |
|---|---|---|---|---|
| ingenuo | — | 54.86 | 110.47 | 1.877 |
| promedio_movil | 2 | 28.45 | 59.57 | 0.973 |
| promedio_movil | 3 | 26.93 | 54.47 | 0.921 |
| promedio_movil | 6 | 26.12 | 51.15 | 0.893 |

6 meses reservados (2014-01 a 2014-06):

| Método | Ventana | MAE | RMSE | WAPE |
|---|---|---|---|---|
| ingenuo | — | 24.45 | 51.24 | 0.633 |
| promedio_movil | 2 | 23.95 | 50.64 | 0.620 |
| promedio_movil | 3 | 24.83 | 50.76 | 0.643 |
| promedio_movil | 6 | 26.86 | 53.60 | 0.695 |

- El promedio móvil supera al ingenuo en los dos cortes. La ventana con menor error cambia
  según el periodo reservado.
- Se eligen **3 meses por defecto**: nunca es el peor y queda a menos de 0.03 de WAPE del
  mejor en ambos casos.
- Con la configuración por defecto se generan 183 pronósticos y se omiten 83 productos
  descontinuados. En 177 de los 183, el promedio móvil tuvo menor MAE que el ingenuo en los
  meses reservados.
- La generación completa tarda unos 0.3 s.

### Limitaciones

- Los errores son altos (WAPE ≈ 0.6–0.9): la demanda depende de pedidos grandes y esporádicos
  de distribuidores. Por eso el pronóstico es exploratorio y cada resultado muestra su error.
- Junio de 2014 solo tiene pedidos en línea (sin distribuidores), lo que baja la demanda del
  último mes. El origen de los datos no permite confirmar si es un mes incompleto, así que se
  usa como está.
- No modela estacionalidad ni tendencia, ni pronostica por ubicación.
