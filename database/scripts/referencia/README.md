# Consultas de referencia de los 11 casos de uso del agente

Cada archivo resuelve, en SQL puro y sin lógica del agente, la parte de AdventureWorks de un
caso de uso de `docs/Especificacion_Sistema_Inteligente_Inventarios.md` §2.2. Sirven como
verdad de referencia para las pruebas de los selectores (H08–H10) y de las herramientas del
agente (H17): si el selector devuelve otra cosa que esta consulta, el selector está mal.

La consulta `12_catalogo_productos.sql` no corresponde a un caso de uso del agente: es la
referencia de la ficha de catálogo que expone `GET /api/products/{id}/` (H08).

## Cómo ejecutarlas

Con el stack levantado:

```bash
docker compose up -d db
docker compose exec -T db bash /referencia/ejecutar_todos.sh -U aw_reader -d inventory
```

Una sola consulta, con parámetros propios:

```bash
docker compose exec -T db psql -U aw_reader -d inventory \
  -v producto_id=870 -f /referencia/01_existencias_producto.sql
```

Las consultas corren como `aw_reader`, lo que comprueba de paso que el usuario de sólo lectura
tiene permisos suficientes.

## Resultados esperados

Los valores se capturaron con el dump versionado (`database/adventureworks/adventureworks.dump`).
Si el dump cambia, hay que actualizar esta tabla y los comentarios de los `.sql`.

| Caso | Archivo | Parámetros por defecto | Resultado esperado |
|---|---|---|---|
| 1 | `01_existencias_producto.sql` | `producto_id=776` | 1 fila: 194 unidades |
| 2 | `02_ubicaciones_producto.sql` | `producto_id=776` | 2 filas: Final Assembly 116, Finished Goods Storage 78 |
| 3 | `03_productos_bajo_umbral.sql` | `umbral=10` | 4 filas, todas con 0 unidades (853, 859, 876, 882); los 72 productos sin fila de existencia no aparecen |
| 4 | `04_movimientos_producto.sql` | `producto_id=870`, junio 2014 | 161 movimientos en total (la consulta muestra 50); todos de tipo `S` |
| 5 | `05_top_vendidos_trimestre.sql` | 2014-04-01 → 2014-06-30 | 10 filas; primera: producto 870 «Water Bottle - 30 oz.», 1 189 unidades en 1 008 pedidos |
| 6 | `06_ordenes_compra_pendientes.sql` | `limite=20` | 237 órdenes con estado 1 o 2; las más antiguas son de 2011 y la 4007 suma 609 422.00 |
| 7 | `07_proveedores_tiempo_entrega.sql` | `minimo_productos=3` | 10 filas; primera: Fitness Association con 55.0 días promedio en 9 productos |
| 8 | `08_productos_riesgo_desabasto.sql` | cobertura < 15 días | 38 productos (la consulta muestra 20); los primeros tienen stock 0 |
| 9 | `09_lotes_proximos_caducar.sql` | — | Pendiente de H05: no hay caducidades en AdventureWorks |
| 10 | `10_explicacion_riesgo.sql` | `producto_id=870` | 1 fila: stock 252, 1 189 vendidas en 91 días, cobertura 19.3 días, lead time mínimo 45 |
| 11 | `11_sin_existencias_antes_de_compra.sql` | cobertura <= lead promedio | 12 filas; primera: producto 876 «Hitch Rack - 4-Bike» con cobertura 0 y lead 45 días |
| 12 | `12_catalogo_productos.sql` | `producto_id=776` | 1 fila: Bikes / Mountain Bikes, talla 42 en Centimeter, peso 20.77 en US pound, fuera de catálogo (sellenddate 2012-05-29) |

## Hallazgos que las consultas documentan

- **Caso 4:** `production.transactionhistory` no guarda ubicación ni saldo; `quantity` siempre es
  positiva y la dirección se deduce del tipo (`S` salida, `P` y `W` entrada).
- **Caso 7:** el histórico de órdenes no discrimina proveedores (4 000 de 4 012 órdenes tardan
  exactamente 9 días). Para comparar proveedores se usa `purchasing.productvendor.averageleadtime`,
  que es un **dato declarado**, no un promedio histórico.
- **Caso 5 y 6:** el port no incluye columnas calculadas del SQL Server (`linetotal`, `totaldue`);
  se reconstruyen como `orderqty * unitprice * (1 - unitpricediscount)` y
  `subtotal + taxamt + freight`.
- **Casos 3, 8 y 11:** la cobertura se calcula con existencias ÷ demanda diaria promedio; si la
  demanda es 0 la cobertura es `NULL` («no disponible»), nunca infinito.
