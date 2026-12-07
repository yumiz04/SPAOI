-- Caso 1 — ¿Cuántas unidades del producto X hay disponibles?
-- Pregunta del agente: «¿Cuántas unidades del producto 776 hay disponibles?»
-- Tablas: production.product, production.productinventory
-- Resultado: total disponible sumando las 14 ubicaciones. Si el producto no tiene
-- fila de existencia se devuelve 0 (no NULL) y se debe indicar «sin existencias registradas».
\set producto_id 776

SELECT p.productid,
       p.name,
       coalesce(sum(pi.quantity), 0)::integer AS unidades_disponibles
FROM production.product p
LEFT JOIN production.productinventory pi ON pi.productid = p.productid
WHERE p.productid = :producto_id
GROUP BY p.productid, p.name;
