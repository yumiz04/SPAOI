-- Caso 8 — ¿Qué productos presentan riesgo alto de desabasto?
-- Tablas: production.product, production.productinventory, sales.salesorderdetail/header
-- Vista previa en SQL puro del indicador que H23 calculará con lógica difusa.
-- Cobertura (días) = existencias / demanda diaria promedio del periodo.
-- Demanda 0 ⇒ cobertura NULL («no disponible»), nunca infinito (AGENTS.md).
\set desde '2014-04-01'
\set hasta '2014-07-01'
\set cobertura_umbral 15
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
calculo AS (
    SELECT p.productid,
           p.name,
           coalesce(s.unidades, 0) AS stock,
           round(dm.unidades / (SELECT dias FROM dias), 3) AS demanda_diaria,
           CASE WHEN dm.unidades = 0 THEN NULL
                ELSE round(coalesce(s.unidades, 0) / (dm.unidades / (SELECT dias FROM dias)), 1)
           END AS cobertura_dias
    FROM production.product p
    LEFT JOIN stock s ON s.productid = p.productid
    JOIN demanda dm ON dm.productid = p.productid
)
SELECT productid, name, stock, demanda_diaria, cobertura_dias
FROM calculo
WHERE cobertura_dias IS NOT NULL
  AND cobertura_dias < :cobertura_umbral
ORDER BY cobertura_dias, productid
LIMIT :limite;
