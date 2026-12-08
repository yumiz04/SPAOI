-- Caso 11 — ¿Qué productos podrían quedarse sin existencias antes de recibir
--            la siguiente compra?
-- Tablas: production.productinventory, sales.salesorderdetail/header,
--         purchasing.productvendor (averageleadtime declarado por producto-proveedor)
-- Criterio: cobertura (días) <= lead time promedio del producto. Es una aproximación
-- determinista; H23 la sustituye por la evaluación difusa explicable.
\set desde '2014-04-01'
\set hasta '2014-07-01'
\set limite 20

WITH params AS (SELECT :'desde'::date AS d0, :'hasta'::date AS d1),
dias AS (SELECT greatest((d1 - d0), 1) AS dias FROM params),
demanda AS (
    SELECT d.productid, sum(d.orderqty)::numeric AS unidades
    FROM sales.salesorderdetail d
    JOIN sales.salesorderheader h ON h.salesorderid = d.salesorderid, params
    WHERE h.orderdate >= params.d0
      AND h.orderdate < params.d1
    GROUP BY d.productid
),
stock AS (
    SELECT productid, sum(quantity)::numeric AS unidades
    FROM production.productinventory
    GROUP BY productid
),
lead AS (
    SELECT pv.productid,
           min(pv.averageleadtime)::numeric AS lead_minimo,
           round(avg(pv.averageleadtime)::numeric, 1) AS lead_promedio,
           count(*) AS proveedores
    FROM purchasing.productvendor pv
    WHERE pv.averageleadtime IS NOT NULL
    GROUP BY pv.productid
),
calculo AS (
    SELECT p.productid,
           p.name,
           coalesce(s.unidades, 0) AS stock,
           round(dm.unidades / (SELECT dias FROM dias), 3) AS demanda_diaria,
           round(coalesce(s.unidades, 0) / (dm.unidades / (SELECT dias FROM dias)), 1) AS cobertura_dias,
           l.lead_promedio,
           l.lead_minimo,
           l.proveedores
    FROM production.product p
    LEFT JOIN stock s ON s.productid = p.productid
    JOIN demanda dm ON dm.productid = p.productid
    JOIN lead l ON l.productid = p.productid
)
SELECT productid, name, stock, demanda_diaria, cobertura_dias, lead_promedio, lead_minimo, proveedores
FROM calculo
WHERE cobertura_dias <= lead_promedio
ORDER BY (cobertura_dias - lead_promedio), cobertura_dias
LIMIT :limite;
