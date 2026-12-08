-- Caso 2 — ¿En qué ubicaciones hay existencias del producto X?
-- Tablas: production.productinventory, production.location
-- Resultado: una fila por ubicación con cantidad > 0. No hay fecha de corte:
-- la cantidad es la foto actual de AdventureWorks.
\set producto_id 776

SELECT l.locationid,
       l.name AS ubicacion,
       pi.quantity AS unidades,
       l.availability AS disponibilidad
FROM production.productinventory pi
JOIN production.location l ON l.locationid = pi.locationid
WHERE pi.productid = :producto_id
  AND pi.quantity > 0
ORDER BY pi.quantity DESC, l.name;
