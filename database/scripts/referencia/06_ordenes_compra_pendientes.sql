-- Caso 6 — ¿Qué órdenes de compra están pendientes?
-- Tablas: purchasing.purchaseorderheader, purchasing.vendor, purchasing.purchaseorderdetail
-- status: 1 pendiente (225), 2 aprobada (12), 3 rechazada (86), 4 completa (3 689).
-- «Pendiente» en el negocio = 1 y 2 (aún no completadas); la consulta devuelve ambas
-- y muestra el estado en texto. El port no tiene totaldue: se reconstruye.
\set limite 20

SELECT poh.purchaseorderid,
       poh.orderdate::date AS fecha_orden,
       v.name AS proveedor,
       poh.status,
       CASE poh.status
            WHEN 1 THEN 'pendiente'
            WHEN 2 THEN 'aprobada'
            WHEN 3 THEN 'rechazada'
            WHEN 4 THEN 'completa'
       END AS estado,
       (poh.subtotal + poh.taxamt + poh.freight)::numeric(14,2) AS total,
       coalesce(sum(pod.orderqty), 0)::integer AS unidades_pedidas,
       coalesce(sum(pod.receivedqty), 0)::integer AS unidades_recibidas
FROM purchasing.purchaseorderheader poh
JOIN purchasing.vendor v ON v.businessentityid = poh.vendorid
LEFT JOIN purchasing.purchaseorderdetail pod ON pod.purchaseorderid = poh.purchaseorderid
WHERE poh.status IN (1, 2)
GROUP BY poh.purchaseorderid, poh.orderdate, v.name, poh.status, poh.subtotal, poh.taxamt, poh.freight
ORDER BY poh.orderdate, poh.purchaseorderid
LIMIT :limite;
