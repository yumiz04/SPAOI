# Políticas de inventario de SPAOI

Política base del prototipo académico SPAOI. Describe cómo se usan los datos y las
recomendaciones del sistema; el área de operaciones debe validarla antes de aplicarla en un
negocio real.

## Principios

La base de datos y los servicios del sistema son la fuente de verdad. El asistente interpreta,
coordina y explica la información, pero no inventa datos ni toma decisiones operativas.

Toda decisión de compra, ajuste de inventario, retiro de mercancía o cambio de proveedor la
toma una persona responsable. Las alertas, cálculos y recomendaciones del sistema son apoyo
para esa decisión, nunca una orden.

## Origen y vigencia de los datos

Los datos operativos provienen de AdventureWorks y son históricos: las ventas abarcan de mayo
de 2011 a junio de 2014 y los movimientos de inventario de julio de 2013 a agosto de 2014. Una
consulta sobre «este mes» o «el año pasado» debe confirmarse con el usuario antes de traducirla
a fechas.

Las existencias por producto y ubicación son una foto sin fecha de corte ni histórico; no se
deben presentar como el inventario de un día concreto.

Los lotes, las alertas, la configuración de riesgo, los pronósticos y los documentos son datos
propios de SPAOI y se registran en el sistema, no en AdventureWorks. Las tablas de
AdventureWorks nunca se modifican desde SPAOI.

## Tipos de información

Toda respuesta o reporte distingue cuatro tipos de información:

- Dato histórico: valor registrado en la base de datos (existencias, ventas, órdenes).
- Cálculo: valor derivado con una fórmula a partir de datos (cobertura, variabilidad, días para
  caducar).
- Pronóstico: estimación de demanda futura con un método estadístico.
- Recomendación: sugerencia de acción que requiere validación humana.

Toda cifra se acompaña de los filtros y del periodo con que se obtuvo.

## Atención de alertas

Cada alerta tiene un estado: pendiente, revisada o resuelta. Un encargado o un administrador
revisa las alertas pendientes empezando por las de severidad crítica y alta. Marcar una alerta
como revisada o resuelta no modifica existencias ni lotes: el ajuste físico se registra por
separado.

## Reabastecimiento

Antes de solicitar una compra se revisan las existencias por ubicación, la demanda histórica, el
pronóstico disponible, el riesgo de desabasto y el tiempo de entrega del proveedor. El tiempo de
entrega declarado por el proveedor y el tiempo histórico real (días entre la orden y el envío)
se consideran por separado. La orden de compra se aprueba fuera del asistente.

## Rotación de lotes

Para productos con fecha de caducidad registrada se aplica «primero en caducar, primero en
salir» (FEFO): se despachan primero los lotes con la fecha de caducidad más próxima. Los lotes
caducados se separan del inventario disponible y no se despachan.

## Documentos de referencia

Solo los administradores cargan documentos al sistema, después de revisar su procedencia y
vigencia. Cada carga es una versión nueva; el asistente consulta la versión vigente de cada
documento y cita el documento y el fragmento de donde obtiene cada afirmación. Si los
documentos no cubren una pregunta, el asistente lo dice en lugar de suponer la respuesta.
