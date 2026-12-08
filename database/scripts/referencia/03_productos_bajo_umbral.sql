-- Caso 3 — ¿Qué productos tienen menos de diez unidades?
-- Tablas: production.product, production.productinventory
-- Sólo se consideran productos con al menos una fila de existencia: los 72 productos
-- sin registro en productinventory no son «stock cero», son «sin datos» y la API debe
-- reportarlos aparte. La capa de servicio decide si excluye descontinuados
-- (product.discontinueddate no nulo); esta consulta no lo hace.
\set umbral 10
\set limite 50

SELECT p.productid,
       p.name,
       sum(pi.quantity)::integer AS unidades
FROM production.productinventory pi
JOIN production.product p ON p.productid = pi.productid
GROUP BY p.productid, p.name
HAVING sum(pi.quantity) < :umbral
ORDER BY unidades, p.productid
LIMIT :limite;
