-- Caso 4 — ¿Qué movimientos tuvo el producto X durante el último mes?
-- Tablas: production.transactionhistory
-- transactionhistory registra el efecto en inventario de ventas ('S', salida),
-- compras ('P', entrada) y órdenes de trabajo ('W', entrada). quantity siempre es
-- positiva: la dirección se deduce del tipo. No guarda ubicación ni saldo.
-- Rango disponible de datos: 2013-07-31 → 2014-08-03.
\set producto_id 870
\set desde '2014-06-01'
\set hasta '2014-06-30'
\set limite 50

SELECT th.transactiondate::date AS fecha,
       th.transactiontype,
       CASE th.transactiontype
            WHEN 'S' THEN 'salida'
            WHEN 'P' THEN 'entrada (compra)'
            WHEN 'W' THEN 'entrada (producción)'
       END AS direccion,
       th.quantity AS unidades,
       th.referenceorderid AS orden_referencia,
       th.referenceorderlineid AS linea_referencia,
       th.actualcost AS costo_unitario
FROM production.transactionhistory th
WHERE th.productid = :producto_id
  AND th.transactiondate >= :'desde'::date
  AND th.transactiondate < :'hasta'::date + interval '1 day'
ORDER BY th.transactiondate DESC, th.transactionid DESC
LIMIT :limite;
