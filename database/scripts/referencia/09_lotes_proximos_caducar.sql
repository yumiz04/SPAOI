-- Caso 9 — ¿Qué productos tienen lotes próximos a caducar?
-- BLOQUEADO HASTA H05: AdventureWorks no registra caducidades. La consulta depende de
-- la tabla de extensión app_lote (producto, ubicación, fecha de caducidad y cantidad
-- restante) y del umbral configurable de días de alerta.
-- Se deja escrita la consulta prevista para cuando exista el esquema app.
\echo 'Caso 9 pendiente de H05: requiere app_lote. No hay caducidades en AdventureWorks.'

-- Consulta prevista (se activará en H05/H11):
--
-- \set umbral_dias 30
-- SELECT l.loteid,
--        p.name AS producto,
--        l.fecha_caducidad,
--        (l.fecha_caducidad::date - current_date) AS dias_restantes,
--        l.cantidad_restante
-- FROM app.app_lote l
-- JOIN production.product p ON p.productid = l.product_id
-- WHERE l.cantidad_restante > 0
--   AND l.fecha_caducidad::date <= current_date + :umbral_dias
-- ORDER BY l.fecha_caducidad, l.loteid;

SELECT 'pendiente H05' AS estado
WHERE false;
