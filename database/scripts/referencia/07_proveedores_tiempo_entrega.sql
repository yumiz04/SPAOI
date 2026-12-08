-- Caso 7 — ¿Qué proveedores tienen mayor tiempo promedio de entrega?
-- Tablas: purchasing.productvendor, purchasing.vendor
-- IMPORTANTE: el histórico de órdenes no sirve para ordenar proveedores: 4 000 de
-- 4 012 órdenes tienen shipdate - orderdate = 9 días (12 tienen 25). Por eso se usa el
-- lead time declarado por par producto–proveedor (averageleadtime, 10–120 días) y se
-- agrega por proveedor. La API debe mostrar este valor como «dato declarado», no como
-- promedio histórico.
\set minimo_productos 3
\set limite 10

SELECT v.businessentityid AS proveedorid,
       v.name AS proveedor,
       count(*) AS productos_suministrados,
       round(avg(pv.averageleadtime)::numeric, 1) AS lead_promedio_dias,
       min(pv.averageleadtime) AS lead_minimo_dias,
       max(pv.averageleadtime) AS lead_maximo_dias
FROM purchasing.productvendor pv
JOIN purchasing.vendor v ON v.businessentityid = pv.businessentityid
WHERE pv.averageleadtime IS NOT NULL
GROUP BY v.businessentityid, v.name
HAVING count(*) >= :minimo_productos
ORDER BY lead_promedio_dias DESC, productos_suministrados DESC
LIMIT :limite;
