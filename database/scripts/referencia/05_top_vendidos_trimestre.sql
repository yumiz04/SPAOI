-- Caso 5 — ¿Cuáles fueron los productos más vendidos durante el último trimestre?
-- Tablas: sales.salesorderdetail, sales.salesorderheader, production.product
-- Último trimestre completo del conjunto: 2014-04-01 → 2014-06-30.
-- Los importes están en la moneda del pedido (13 976 de 31 465 tienen tipo de cambio),
-- por eso se agrega por unidades y no por totaldue.
-- El port no incluye la columna calculada linetotal: se reconstruye con
-- orderqty * unitprice * (1 - unitpricediscount).
\set desde '2014-04-01'
\set hasta '2014-07-01'
\set limite 10

SELECT p.productid,
       p.name,
       sum(d.orderqty)::integer AS unidades_vendidas,
       count(DISTINCT h.salesorderid) AS pedidos,
       sum(d.orderqty * d.unitprice * (1 - d.unitpricediscount))::numeric(14,2) AS importe_lineas
FROM sales.salesorderdetail d
JOIN sales.salesorderheader h ON h.salesorderid = d.salesorderid
JOIN production.product p ON p.productid = d.productid
WHERE h.orderdate >= :'desde'::date
  AND h.orderdate < :'hasta'::date
GROUP BY p.productid, p.name
ORDER BY unidades_vendidas DESC, p.productid
LIMIT :limite;
