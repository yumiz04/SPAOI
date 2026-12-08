# Definiciones de indicadores de inventario

Definiciones que usa SPAOI para calcular y explicar indicadores. Cada indicador indica su tipo:
dato histórico, cálculo o pronóstico.

## Existencia disponible

Tipo: dato histórico. Cantidad registrada de un producto en una ubicación según el inventario de
AdventureWorks. Es una foto sin fecha de corte.

## Demanda diaria promedio

Tipo: cálculo. Unidades vendidas o consumidas en un periodo divididas entre el número de días del
periodo. Un periodo sin registros no equivale automáticamente a demanda cero: antes hay que
validar si faltan datos.

## Cobertura de inventario

Tipo: cálculo. Días que alcanzaría la existencia disponible con la demanda diaria promedio.

cobertura_dias = existencia_disponible / demanda_diaria_promedio

Si la demanda diaria promedio es cero, la cobertura es «no disponible»: nunca se presenta como
infinita.

## Variabilidad de la demanda (coeficiente de variación)

Tipo: cálculo. Mide cuánto cambia la demanda entre periodos.

CV = desviacion_estandar_demanda / demanda_media

Si la demanda media es cero, el coeficiente de variación es «no disponible».

## Tiempo de entrega (lead time)

- Lead time declarado: días de entrega que el proveedor declara para cada producto (dato
  histórico de AdventureWorks). Se resume con promedio, mínimo y máximo.
- Lead time histórico: promedio real de días entre la fecha de la orden de compra y su envío
  (cálculo). En AdventureWorks casi todas las órdenes tardan 9 días, por lo que no sirve para
  comparar proveedores.

## Riesgo de desabasto

Tipo: cálculo del módulo de lógica difusa. Combina cobertura, tiempo de entrega y variabilidad
de la demanda en un puntaje de 0 a 100:

- 0 a 34: riesgo bajo.
- 35 a 69: riesgo medio.
- 70 a 100: riesgo alto.

Estos límites son parámetros iniciales del prototipo y se calibran con escenarios de prueba; no
son umbrales universales. La evaluación entrega el puntaje, el nivel, las variables usadas, las
reglas activadas, los datos faltantes y la fecha de cálculo.

## Pronóstico de demanda

Tipo: pronóstico. Estimación de la demanda futura por producto y ubicación con un promedio móvil
de los últimos N periodos, comparado contra un pronóstico ingenuo (el último periodo). Se guarda
con el método, la ventana, el horizonte y la fecha de generación. Un pronóstico nunca se presenta
como dato histórico.

## Días para caducar

Tipo: cálculo. Días naturales entre hoy y la fecha de caducidad registrada de un lote; 0 es
«caduca hoy» y un valor negativo indica que ya caducó. Sin fecha registrada no se calcula.
