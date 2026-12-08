-- Caso 12 (H08) — Ficha de catálogo del producto X
-- Pregunta que resuelve: «¿A qué categoría pertenece el producto 776 y en qué unidad
-- se expresa su talla y su peso?»
-- Tablas: production.product, production.productsubcategory, production.productcategory,
--         production.unitmeasure
-- Resultado: una fila por producto con su subcategoría, su categoría y el nombre de las
-- unidades de talla y peso. AdventureWorks no guarda una unidad de venta por producto:
-- sólo existen la de la talla (sizeunitmeasurecode) y la del peso (weightunitmeasurecode).
-- `fuera_de_catalogo` marca los productos con sellenddate o discontinueddate.
\set producto_id 776

SELECT p.productid,
       p.productnumber,
       p.name,
       p.color,
       p.size,
       su.name AS unidad_talla,
       p.weight,
       wu.name AS unidad_peso,
       p.listprice,
       p.standardcost,
       s.name AS subcategoria,
       c.name AS categoria,
       p.sellstartdate,
       p.sellenddate,
       (p.sellenddate IS NOT NULL OR p.discontinueddate IS NOT NULL) AS fuera_de_catalogo
FROM production.product p
LEFT JOIN production.productsubcategory s
       ON s.productsubcategoryid = p.productsubcategoryid
LEFT JOIN production.productcategory c
       ON c.productcategoryid = s.productcategoryid
LEFT JOIN production.unitmeasure su
       ON su.unitmeasurecode = p.sizeunitmeasurecode
LEFT JOIN production.unitmeasure wu
       ON wu.unitmeasurecode = p.weightunitmeasurecode
WHERE p.productid = :producto_id;
