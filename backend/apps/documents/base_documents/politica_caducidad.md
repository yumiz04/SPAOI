# Política de caducidad de lotes

Política base del prototipo académico SPAOI para productos con caducidad. Describe las reglas
que aplica el sistema; el área de operaciones debe validarla antes de aplicarla en un negocio
real.

## Registro de lotes

AdventureWorks no registra lotes ni fechas de caducidad, por lo que los lotes son una extensión
de SPAOI. Solo un administrador registra, corrige o elimina lotes. Cada lote indica producto,
ubicación, código de lote, fecha de ingreso, cantidad restante y, de forma opcional, fecha de
caducidad. El código de lote no se repite para un mismo producto y ubicación.

La fecha de caducidad nunca se infiere ni se estima. Un lote sin fecha registrada se clasifica
como «sin caducidad registrada» y no genera alertas de caducidad.

## Umbral de caducidad próxima

El umbral de días se configura con el parámetro EXPIRY_ALERT_DAYS, que por defecto es de 30
días naturales. Los días se cuentan por fecha natural: 0 significa que el lote caduca hoy y un
valor negativo indica cuántos días hace que caducó.

## Estado de caducidad

- Caducado: la fecha de caducidad ya pasó.
- Caduca pronto (próximo): caduca hoy o dentro del umbral de días.
- Vigente: caduca después del umbral.
- Sin caducidad registrada: el lote no tiene fecha de caducidad.

## Alertas de caducidad

Las alertas de caducidad se generan con el proceso generate_expiry_alerts, que se ejecuta de
forma programada o a petición del equipo. Solo considera lotes con cantidad restante mayor que
cero y con fecha de caducidad registrada.

Se mantiene una sola alerta pendiente por producto y ubicación, con el lote más urgente y el
número de lotes afectados. La severidad se asigna así:

- Crítica: el lote ya caducó o caduca hoy.
- Alta: caduca dentro del primer tercio del umbral (con el umbral de 30 días, en 10 días o
  menos).
- Media: caduca en el resto del umbral.

Una alerta resuelta no se reabre. Si el lote sigue próximo a caducar, la siguiente ejecución
crea una alerta pendiente nueva.

## Acciones ante un lote próximo a caducar o caducado

1. Revisar la alerta y confirmar físicamente la cantidad del lote.
2. Despachar primero los lotes que caducan antes (FEFO).
3. Separar los lotes caducados del inventario disponible y registrar su baja.
4. Marcar la alerta como revisada o resuelta.

Las alertas son avisos para revisión humana: no cambian las existencias ni la cantidad del lote.
