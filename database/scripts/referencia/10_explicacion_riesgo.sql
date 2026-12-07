-- Caso 10 — ¿Por qué el sistema considera que un producto tiene riesgo alto?
-- BLOQUEADO HASTA H05/H23: la explicación sale de app_evaluacion_riesgo, que guarda
-- score, nivel, variables de entrada y reglas activadas de la lógica difusa.
-- Esta consulta sólo demuestra la parte de AdventureWorks que alimenta la evaluación.
\set producto_id 870
\set desde '2014-04-01'
\set hasta '2014-07-01'

WITH params AS (SELECT :'desde'::date AS d0, :'hasta'::date AS d1),
dias AS (SELECT greatest((d1 - d0), 1) AS dias FROM params),
demanda AS (
    SELECT d.productid, sum(d.orderqty)::numeric AS unidades
    FROM sales.salesorderdetail d
    JOIN sales.salesorderheader h ON h.salesorderid = d.salesorderid, params
    WHERE h.orderdate >= params.d0
      AND h.orderdate < params.d1
      AND d.productid = :producto_id
    GROUP BY d.productid
),
stock AS (
    SELECT productid, sum(quantity)::numeric AS unidades
    FROM production.productinventory
    WHERE productid = :producto_id
    GROUP BY productid
)
SELECT p.productid,
       p.name,
       coalesce(s.unidades, 0) AS stock,
       coalesce(dm.unidades, 0) AS unidades_vendidas_periodo,
       (SELECT dias FROM dias) AS dias_periodo,
       CASE WHEN coalesce(dm.unidades, 0) = 0 THEN NULL
            ELSE round(coalesce(s.unidades, 0) / (dm.unidades / (SELECT dias FROM dias)), 1)
       END AS cobertura_dias,
       (SELECT round(min(pv.averageleadtime)::numeric, 1)
        FROM purchasing.productvendor pv
        WHERE pv.productid = :producto_id) AS lead_time_minimo
FROM production.product p
LEFT JOIN stock s ON s.productid = p.productid
LEFT JOIN demanda dm ON dm.productid = p.productid
WHERE p.productid = :producto_id;
