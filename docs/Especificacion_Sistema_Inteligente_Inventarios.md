# Especificación funcional y plan de desarrollo

## Sistema Inteligente de Gestión y Análisis de Inventarios

**Versión:** 1.0\
**Fecha:** 7 de diciembre de 2026\
**Stack principal:** Django + Django REST Framework, React + Vite,
PostgreSQL, LangChain/LangGraph y Docker Compose.

------------------------------------------------------------------------

## 1. Resumen ejecutivo

El proyecto consiste en desarrollar una aplicación web académica para
consultar, analizar y supervisar información de inventarios. La fuente
operativa principal será **AdventureWorks adaptada a PostgreSQL**. Sobre
ella se incorporarán tablas propias para cubrir necesidades que el
esquema de ejemplo no representa directamente, como lotes, caducidades,
alertas, parámetros de riesgo y pronósticos.

La aplicación tendrá una interfaz web construida con React y Vite, un
backend Django/DRF y un agente inteligente. El agente interpretará
preguntas en lenguaje natural, decidirá qué herramientas autorizadas
utilizará y convertirá los resultados en explicaciones comprensibles.

### 1.1 Objetivo general

Construir un sistema web que permita consultar información operativa de
inventarios y utilizarla para identificar situaciones que puedan
provocar desabasto, apoyando el análisis mediante un agente de IA y un
módulo de evaluación de riesgo basado en lógica difusa.

### 1.2 Objetivos específicos

-   Consultar productos, categorías y existencias por ubicación.
-   Consultar movimientos de inventario, ventas históricas y órdenes de
    compra.
-   Consultar proveedores y tiempos de entrega.
-   Registrar y consultar lotes y fechas de caducidad.
-   Calcular indicadores de cobertura y riesgo de desabasto.
-   Generar pronósticos sencillos de demanda como apoyo exploratorio.
-   Permitir consultas en lenguaje natural mediante un agente.
-   Mostrar resultados, indicadores, alertas y explicaciones en una
    interfaz web.
-   Mantener una arquitectura modular, reproducible y ejecutable
    mediante Docker Compose.

### 1.3 Alcance académico

El resultado esperado es un prototipo funcional demostrable, no un ERP
comercial ni un sistema autónomo que ejecute compras reales. Las
decisiones de compra, ajustes de inventario y cambios operativos deberán
requerir intervención humana.

------------------------------------------------------------------------

## 2. Alcance funcional del producto

### 2.1 Funcionalidades principales

  -----------------------------------------------------------------------
  Módulo                              Funcionalidades
  ----------------------------------- -----------------------------------
  Autenticación                       Inicio y cierre de sesión, sesión
                                      de usuario y protección de rutas

  Panel principal                     Indicadores generales, alertas
                                      relevantes y resumen de inventario

  Productos                           Búsqueda, detalle, categorías y
                                      unidades

  Existencias                         Cantidad disponible por producto y
                                      ubicación

  Movimientos                         Consulta de entradas, salidas y
                                      ajustes históricos

  Ventas                              Consulta de ventas históricas por
                                      periodo y producto

  Compras                             Consulta de órdenes de compra y su
                                      estado

  Proveedores                         Datos del proveedor e historial
                                      disponible de entregas

  Lotes y caducidad                   Registro y consulta de lotes,
                                      fechas de caducidad y cantidades

  Riesgo de desabasto                 Evaluación del riesgo por producto
                                      y ubicación

  Pronósticos                         Estimación sencilla de demanda
                                      futura con método estadístico base

  Asistente IA                        Consultas en lenguaje natural
                                      mediante herramientas de lectura

  Administración                      Gestión de usuarios, parámetros y
                                      políticas de riesgo
  -----------------------------------------------------------------------

### 2.2 Casos de uso del agente

El agente debe poder responder preguntas como:

1.  ¿Cuántas unidades del producto X hay disponibles?
2.  ¿En qué ubicaciones hay existencias del producto X?
3.  ¿Qué productos tienen menos de diez unidades?
4.  ¿Qué movimientos tuvo el producto X durante el último mes?
5.  ¿Cuáles fueron los productos más vendidos durante el último
    trimestre?
6.  ¿Qué órdenes de compra están pendientes?
7.  ¿Qué proveedores tienen mayor tiempo promedio de entrega?
8.  ¿Qué productos presentan riesgo alto de desabasto?
9.  ¿Qué productos tienen lotes próximos a caducar?
10. ¿Por qué el sistema considera que un producto tiene riesgo alto?
11. ¿Qué productos podrían quedarse sin existencias antes de recibir la
    siguiente compra?

Las respuestas deben mostrar el periodo, ubicación, unidad de medida y
demás filtros aplicados. Si falta un dato indispensable ---por ejemplo,
el producto o el periodo--- el agente debe solicitar aclaración en vez
de inventar un filtro.

### 2.3 Fuera de alcance para la primera versión

-   Crear o autorizar órdenes de compra reales.
-   Modificar existencias de AdventureWorks desde el agente.
-   Ejecutar pagos o comunicarse con proveedores.
-   Optimizar automáticamente toda la cadena de suministro.
-   Entrenar un modelo fundacional propio.
-   Garantizar predicciones exactas de demanda.
-   Sustituir el criterio del responsable de inventarios.

------------------------------------------------------------------------

## 3. Decisiones tecnológicas recomendadas

Las decisiones siguientes priorizan rapidez de desarrollo, facilidad de
integración y bajo costo para un proyecto académico.

  -----------------------------------------------------------------------
  Área                    Tecnología recomendada  Motivo
  ----------------------- ----------------------- -----------------------
  Frontend                React + Vite            Desarrollo rápido de
                                                  SPA y ecosistema amplio

  UI                      Material UI o shadcn/ui Componentes
                                                  reutilizables para
                                                  tablas, formularios y
                                                  paneles

  Backend                 Django + Django REST    ORM, autenticación,
                          Framework               administración y API
                                                  REST integrados

  Base de datos           PostgreSQL              Persistencia relacional
                                                  y consultas analíticas

  Datos vectoriales       pgvector                Mantener embeddings y
                                                  datos relacionales en
                                                  PostgreSQL

  Agente                  LangChain + LangGraph   Herramientas y flujo
                                                  controlado del agente

  Técnica de IA           Lógica difusa           Adecuada para
                                                  clasificar riesgo con
                                                  variables imprecisas

  LLM remoto              Gemini 3.8 Flash,       Buen punto de partida
                          sujeto a disponibilidad para un agente con
                          de cuota gratuita       herramientas

  LLM local               Ollama + Qwen3 8B o     Ejecución local sin
                          Gemma 4 de tamaño       depender de una API
                          compatible              externa

  Pruebas backend         pytest +                Pruebas unitarias y de
                          pytest-django + DRF     API
                          APIClient               

  Pruebas frontend        Vitest + React Testing  Pruebas de componentes
                          Library                 y comportamiento

  Pruebas E2E             Playwright              Validación de flujos
                                                  completos

  Contenedores            Docker + Docker Compose Entorno reproducible
                                                  para todo el equipo
  -----------------------------------------------------------------------

### 3.1 Modelo LLM en línea

**Primera recomendación: Gemini 3.8 Flash mediante Gemini API.**

Identificador de modelo: `gemini-3.8-flash`.

Razones: - Es un modelo estable documentado por Google a la fecha de
elaboración de este documento. - Google publica una modalidad gratuita
para determinados modelos y límites. - Está orientado a flujos de
trabajo de agentes y tareas de varios pasos. - Permite integrar el
modelo desde el backend sin exponer la clave al navegador.

Consideraciones: - La cuota gratuita tiene límites que pueden cambiar. -
La disponibilidad del modelo y de la cuota debe comprobarse al crear el
proyecto en Google AI Studio. - En el nivel gratuito, Google indica que
el contenido puede utilizarse para mejorar sus productos. No enviar
información confidencial o datos personales reales. - No debe suponerse
que el nivel gratuito es suficiente para producción.

**Alternativas en línea:**

  -----------------------------------------------------------------------
  Proveedor         Opción            Ventaja           Limitación
  ----------------- ----------------- ----------------- -----------------
  Google AI Studio  Gemini 3.8 Flash  Recomendación     Límites y
                                      principal; cuota  políticas de
                                      gratuita          datos del nivel
                                      publicada         gratuito

  OpenRouter        Modelos con       Permite probar    Límites
                    sufijo `:free`    diferentes        estrictos;
                                      proveedores       disponibilidad
                                      mediante una API  variable por
                                      común             modelo

  Groq              Modelos           Inferencia rápida Catálogo, límites
                    disponibles en su y API compatible  y disponibilidad
                    plan gratuito     con patrones      cambian
                    para              comunes           
                    desarrolladores                     
  -----------------------------------------------------------------------

OpenRouter publica límites para modelos gratuitos; al momento de
consulta indica 20 solicitudes por minuto y 50 por día para variantes
gratuitas, con condiciones adicionales si se compran créditos. No debe
considerarse una cuota garantizada permanente.

### 3.2 Modelos locales

La aplicación debe poder cambiar entre proveedor remoto y local mediante
variables de entorno. No se debe acoplar la lógica del agente a un único
proveedor.

**Recomendación local inicial: Ollama + Qwen3 8B.**

-   Adecuado como punto de partida para experimentar con un modelo
    local.
-   La capacidad real de uso de herramientas debe probarse con las
    versiones concretas del modelo y del runtime.
-   Requiere memoria RAM y, preferentemente, GPU suficiente para una
    experiencia fluida.

**Alternativa: Gemma 4 en el tamaño que soporte el equipo.**

-   La biblioteca de Ollama publica variantes de distintos tamaños.
-   Elegir una variante pequeña si el equipo no tiene GPU dedicada o
    dispone de memoria limitada.
-   Validar las llamadas a herramientas antes de adoptarla como modelo
    principal.

Comandos iniciales de ejemplo:

``` bash
ollama pull qwen3:8b
ollama run qwen3:8b
```

El identificador exacto disponible debe verificarse en la biblioteca de
Ollama antes de fijarlo en `compose.yaml`.

### 3.3 Criterio para elegir el modelo

No elegir el LLM solamente por su capacidad de conversación. Para este
proyecto debe evaluarse:

1.  Calidad al interpretar preguntas en español.
2.  Precisión al seleccionar herramientas.
3.  Validez de argumentos estructurados.
4.  Capacidad para abstenerse cuando no hay información.
5.  Latencia promedio.
6.  Límites de solicitudes y costo.
7.  Facilidad de ejecución local.

Se recomienda implementar una interfaz de proveedor (`LLM_PROVIDER`) y
ejecutar el mismo conjunto de pruebas con el modelo remoto y el local.

### 3.4 Recomendación de autenticación

Para la primera versión se recomienda **autenticación por sesión de
Django**, utilizando el sistema de autenticación nativo.

Motivos: - Django ya incluye usuarios, contraseñas con hash, sesiones,
permisos y grupos. - Evita implementar rotación de refresh tokens y
lógica JWT innecesaria para una SPA propia. - Es suficiente para una
aplicación web académica de primera parte.

Configuración de desarrollo recomendada: - React solicita las rutas
`/api/...`. - Vite utiliza un proxy hacia Django. - El navegador
conserva la cookie de sesión. - Se utiliza protección CSRF en
operaciones que modifican información. - Las cookies se configuran como
`HttpOnly`, `SameSite` apropiado y `Secure` en HTTPS.

En producción, servir frontend y API bajo el mismo dominio mediante
proxy inverso simplifica el manejo de cookies y CSRF.

**No guardar tokens de sesión ni credenciales en `localStorage`.**

Si el proyecto necesitara en el futuro clientes móviles o terceros, se
podría evaluar JWT con Django REST Framework SimpleJWT, pero no es la
opción inicial más sencilla para este alcance.

------------------------------------------------------------------------

## 4. Arquitectura general

### 4.1 Arquitectura propuesta

Se propone una arquitectura modular con Django como backend principal.
El agente se ejecutará como módulo del backend durante la primera
versión para reducir complejidad operacional. La lógica de agente debe
quedar aislada para poder extraerse posteriormente a un servicio FastAPI
si la rúbrica exige ese microservicio.

``` mermaid
flowchart TD
    U[Usuario] --> FE[React + Vite]
    FE -->|HTTP /api| BE[Django + DRF]
    BE --> AUTH[Autenticación y permisos]
    BE --> APP[Servicios de inventario]
    APP --> AW[(AdventureWorks PostgreSQL)]
    APP --> EXT[(Tablas de extensión)]
    BE --> AG[Agente LangChain / LangGraph]
    AG --> LLM[Proveedor LLM]
    AG --> TOOLS[Herramientas autorizadas]
    TOOLS --> APP
    AG --> RAG[Retriever RAG]
    RAG --> VDB[(PostgreSQL + pgvector)]
    AG --> FUZZY[Módulo de lógica difusa]
    FUZZY --> APP
```

### 4.2 Componentes

**Frontend** - Inicio de sesión. - Dashboard de inventarios. - Catálogo
y detalle de productos. - Existencias por ubicación. - Historial de
movimientos y ventas. - Compras y proveedores. - Alertas y análisis de
riesgo. - Interfaz conversacional del agente.

**Backend Django** - Autenticación, sesiones y permisos. - API REST. -
Servicios de consulta a AdventureWorks. - Modelos adicionales de
inventario. - Servicio de riesgo y pronóstico. - Orquestación del
agente. - Registro de conversaciones, llamadas a herramientas y
auditoría.

**PostgreSQL** - Esquema de AdventureWorks. - Esquema propio de la
aplicación. - Extensión pgvector para documentos y embeddings, si se
habilita.

### 4.3 Organización de esquemas

Se recomienda separar lógicamente las tablas:

-   `aw`: tablas originales importadas de AdventureWorks, si se decide
    renombrar o aislar el esquema.
-   `app`: usuarios de dominio, lotes, caducidades, alertas,
    configuración y pronósticos.
-   `rag`: documentos, fragmentos y embeddings, si se decide separar
    esta información.

La estructura exacta depende de cómo venga el respaldo PostgreSQL de
AdventureWorks. Antes de definir consultas debe inspeccionarse el
esquema real y documentar sus nombres, relaciones y tipos.

**Regla fundamental:** no modificar directamente las tablas originales
de AdventureWorks para agregar funciones nuevas. Las extensiones deben
vivir en tablas propias y relacionarse mediante claves externas o
identificadores de referencia cuando sea viable.

------------------------------------------------------------------------

## 5. Integración de AdventureWorks para PostgreSQL

AdventureWorks será la fuente principal de información histórica y
operativa. El equipo debe utilizar una distribución compatible con
PostgreSQL; no asumir que el esquema de SQL Server es idéntico al
portado.

### 5.1 Dominios de información que se consultarán

  -----------------------------------------------------------------------
  Necesidad                           Dominio/tablas de AdventureWorks
                                      que deben localizarse
  ----------------------------------- -----------------------------------
  Productos                           `Production.Product`

  Categorías                          `Production.ProductCategory` y
                                      `Production.ProductSubcategory`

  Existencias                         `Production.ProductInventory`

  Ubicaciones                         `Production.Location`

  Movimientos                         `Production.TransactionHistory` y/o
                                      historial equivalente del port

  Ventas                              `Sales.SalesOrderHeader` y
                                      `Sales.SalesOrderDetail`

  Proveedores                         `Purchasing.Vendor`

  Órdenes de compra                   `Purchasing.PurchaseOrderHeader` y
                                      `Purchasing.PurchaseOrderDetail`

  Recepciones                         Tablas de detalle/recepción
                                      disponibles en la versión importada
  -----------------------------------------------------------------------

Los nombres anteriores son referencias conceptuales del modelo
AdventureWorks. Se debe verificar su existencia y estructura en la
distribución PostgreSQL que el equipo descargue.

### 5.2 Actividades de integración

1.  Obtener la distribución de AdventureWorks para PostgreSQL.
2.  Levantar una base de datos de prueba.
3.  Inspeccionar esquemas, tablas, claves primarias y foráneas.
4.  Elaborar un diccionario de datos reducido para las entidades
    utilizadas.
5.  Crear consultas SQL de referencia para cada caso de uso.
6.  Validar resultados directamente contra la base importada.
7.  Crear vistas de lectura cuando simplifiquen consultas recurrentes.
8.  Configurar acceso de solo lectura desde los servicios de consulta.

### 5.3 Seguridad y consistencia

-   Crear un usuario PostgreSQL de lectura para consultar
    AdventureWorks.
-   No permitir que el agente genere SQL libre y lo ejecute
    directamente.
-   Utilizar consultas parametrizadas y servicios explícitos.
-   Limitar filas y periodos máximos por consulta.
-   Registrar qué usuario solicitó cada consulta.
-   No exponer credenciales de PostgreSQL al frontend.

------------------------------------------------------------------------

## 6. Modelo de datos complementario

AdventureWorks no representa directamente todas las necesidades
adicionales del proyecto. Se crearán tablas propias para extenderlo.

### 6.1 Entidades propuestas

  ----------------------------------------------------------------------------
  Entidad                      Propósito               Campos principales
                                                       sugeridos
  ---------------------------- ----------------------- -----------------------
  `app_lote`                   Registrar lotes de      id, product_id,
                               productos               location_id,
                                                       codigo_lote,
                                                       fecha_ingreso,
                                                       fecha_caducidad,
                                                       cantidad

  `app_alerta`                 Registrar alertas       id, product_id,
                                                       location_id, tipo,
                                                       severidad, mensaje,
                                                       estado, created_at

  `app_configuracion_riesgo`   Configurar umbrales y   id, cobertura_baja,
                               parámetros              cobertura_critica,
                                                       variabilidad_alta,
                                                       activo

  `app_pronostico`             Guardar resultados de   id, product_id,
                               pronóstico              location_id,
                                                       fecha_generacion,
                                                       horizonte,
                                                       demanda_estimada,
                                                       metodo

  `app_evaluacion_riesgo`      Conservar evaluaciones  id, product_id,
                                                       location_id, fecha,
                                                       score, nivel,
                                                       explicacion

  `app_documento`              Documentos usados por   id, nombre, tipo,
                               RAG                     version, estado,
                                                       fecha_carga

  `app_fragmento_documento`    Fragmentos indexados    id, documento_id,
                                                       contenido, embedding

  `app_conversacion`           Conversaciones del      id, usuario_id, titulo,
                               usuario                 created_at

  `app_mensaje`                Mensajes del chat       id, conversacion_id,
                                                       rol, contenido,
                                                       created_at

  `app_evento_agente`          Auditoría de decisiones id, mensaje_id,
                                                       herramienta,
                                                       argumentos_resumidos,
                                                       resultado_resumido,
                                                       duracion_ms
  ----------------------------------------------------------------------------

### 6.2 Consideraciones de diseño

-   Utilizar `DecimalField` para cantidades monetarias; no usar `float`
    para dinero.
-   Definir restricciones `CHECK` para cantidades y rangos válidos.
-   Utilizar índices sobre `product_id`, `location_id`, fechas y
    estados.
-   Guardar fechas con zona horaria coherente.
-   Evitar duplicar sin necesidad los datos de AdventureWorks.
-   Definir claramente si `cantidad` en lotes representa cantidad
    inicial o cantidad restante.
-   La cantidad total por ubicación debe poder conciliarse con las
    existencias de la fuente operativa.

### 6.3 Lotes y caducidad

Los lotes son una extensión del sistema, no un dato que deba suponerse
existente en AdventureWorks.

Para una primera versión: - El usuario administrador podrá registrar
lotes. - Cada lote estará asociado a un producto y ubicación. - Se
registrará fecha de caducidad y cantidad restante. - Se generarán
alertas por caducidad próxima. - Se definirá un umbral configurable de
días para alertar.

No se debe inferir una fecha de caducidad cuando no exista información
registrada.

------------------------------------------------------------------------

## 7. Diseño del agente inteligente

### 7.1 Alcance

El sistema tendrá **un solo agente inteligente**. Este agente contará
con herramientas especializadas; las herramientas no deben confundirse
con agentes autónomos independientes.

Se recomienda usar LangChain para integrar el LLM y definir
herramientas, y LangGraph para controlar el ciclo de decisión, ejecución
y respuesta.

### 7.2 Flujo de operación

1.  El usuario envía una pregunta.
2.  Django valida la sesión y permisos.
3.  El backend entrega al agente la pregunta y el contexto permitido.
4.  El agente interpreta la intención.
5.  El agente selecciona una o más herramientas autorizadas.
6.  Las herramientas consultan servicios de dominio, RAG o lógica
    difusa.
7.  El agente recibe resultados estructurados.
8.  El agente redacta una respuesta basada en esos resultados.
9.  El backend registra el intercambio y la ejecución de herramientas.
10. React muestra respuesta, datos y referencias disponibles.

### 7.3 Herramientas que tendrá el agente

  -------------------------------------------------------------------------------
  Herramienta                     Función                 Tipo de acceso
  ------------------------------- ----------------------- -----------------------
  `buscar_productos`              Buscar productos por    Lectura
                                  nombre o identificador  

  `consultar_existencias`         Consultar cantidades    Lectura
                                  por producto y          
                                  ubicación               

  `consultar_movimientos`         Consultar movimientos   Lectura
                                  por periodo             

  `consultar_ventas`              Consultar ventas        Lectura
                                  históricas              

  `consultar_ordenes_compra`      Consultar órdenes y     Lectura
                                  estados                 

  `consultar_proveedores`         Consultar proveedores y Lectura
                                  entregas                

  `consultar_lotes`               Consultar lotes y       Lectura
                                  caducidades             

  `evaluar_riesgo_desabasto`      Ejecutar el módulo de   Cálculo
                                  lógica difusa           

  `consultar_pronostico`          Consultar pronóstico    Lectura
                                  estadístico             

  `buscar_politicas_inventario`   Recuperar políticas y   Lectura
                                  documentación con RAG   
  -------------------------------------------------------------------------------

### 7.4 Reglas obligatorias del agente

-   Nunca inventar existencias, ventas, fechas ni proveedores.
-   No presentar una estimación como si fuera un dato histórico.
-   Diferenciar dato real, cálculo, pronóstico y recomendación.
-   Incluir filtros y periodo consultado.
-   Pedir aclaración cuando la solicitud sea ambigua.
-   No ejecutar operaciones de escritura sobre AdventureWorks.
-   No permitir que el LLM construya y ejecute SQL arbitrario.
-   Validar argumentos de cada herramienta con esquemas tipados.
-   Respetar permisos del usuario antes de consultar información.
-   Si una herramienta falla, informar que no fue posible obtener el
    dato.
-   Si no hay resultados, decirlo explícitamente.
-   No revelar prompts internos, secretos ni credenciales.

### 7.5 Ejemplo de respuesta esperada

**Pregunta:** ¿Qué productos tienen mayor riesgo de desabasto?

**Respuesta ilustrativa:**

> Se encontraron 3 productos con riesgo alto en las ubicaciones
> consultadas.
>
> -   Producto A: cobertura estimada de 2 días; tiempo de entrega
>     promedio de 7 días.
> -   Producto B: cobertura estimada de 4 días; tiempo de entrega
>     promedio de 9 días.
> -   Producto C: cobertura estimada de 3 días; demanda reciente con
>     alta variabilidad.
>
> El nivel de riesgo se calculó mediante el módulo de lógica difusa. Los
> resultados son alertas de apoyo y deben validarse antes de realizar
> una compra.

Los valores anteriores son ficticios y solo ilustran el formato.

------------------------------------------------------------------------

## 8. Técnica de IA seleccionada: lógica difusa

### 8.1 Justificación

Se recomienda **lógica difusa** como técnica adicional de IA porque el
problema de desabasto depende de variables que no siempre tienen límites
rígidos.

Por ejemplo, una cobertura de inventario de 5 días no es automáticamente
segura o peligrosa en todos los productos. Su interpretación depende del
tiempo de entrega, el comportamiento de la demanda y la variabilidad.

La lógica difusa permite representar conceptos lingüísticos como: -
Cobertura baja, media y alta. - Tiempo de entrega corto, medio y
largo. - Variabilidad baja, media y alta. - Riesgo bajo, medio y alto.

Es más rápida de implementar y explicar que entrenar una red neuronal
propia con un conjunto de datos que quizá no esté etiquetado.

### 8.2 Variables de entrada

  -----------------------------------------------------------------------
  Variable                Descripción             Ejemplo de unidad
  ----------------------- ----------------------- -----------------------
  Cobertura               Días que alcanzaría el  Días
                          inventario actual según 
                          demanda estimada        

  Tiempo de entrega       Tiempo esperado para    Días
                          recibir una orden del   
                          proveedor               

  Variabilidad de demanda Variación histórica de  Coeficiente o
                          la demanda              porcentaje
  -----------------------------------------------------------------------

La cobertura puede calcularse como:

`cobertura_dias = existencia_disponible / demanda_diaria_promedio`

Si la demanda diaria promedio es cero, la cobertura debe tratarse como
indefinida y no como infinito operativo sin explicación.

La variabilidad puede calcularse con el coeficiente de variación:

`CV = desviacion_estandar_demanda / demanda_media`

Si la media es cero, el indicador debe tratarse como no disponible.

### 8.3 Variable de salida

**Riesgo de desabasto:** valor normalizado de 0 a 100.

Clasificación de presentación sugerida: - 0--34: bajo. - 35--69:
medio. - 70--100: alto.

Los límites son parámetros iniciales del prototipo y deben calibrarse
con escenarios de prueba; no son umbrales universales.

### 8.4 Reglas difusas iniciales

  Cobertura   Tiempo de entrega   Variabilidad   Riesgo esperado
  ----------- ------------------- -------------- -----------------
  Baja        Largo               Alta           Muy alto
  Baja        Medio               Media/Alta     Alto
  Baja        Corto               Baja           Medio
  Media       Largo               Alta           Alto
  Media       Corto               Baja           Bajo
  Alta        Largo               Alta           Medio
  Alta        Corto               Baja           Muy bajo

El equipo debe definir funciones de pertenencia triangulares o
trapezoidales, método de inferencia y defuzzificación. Se puede utilizar
`scikit-fuzzy` si la versión del entorno es compatible.

### 8.5 Salida explicable

La herramienta no debe devolver únicamente un número. Debe entregar: -
Puntaje de riesgo. - Nivel lingüístico. - Variables utilizadas. - Reglas
relevantes activadas. - Datos faltantes. - Fecha de cálculo.

Esto permite que el agente explique por qué un producto fue clasificado
con riesgo alto.

------------------------------------------------------------------------

## 9. Pronóstico de demanda

El pronóstico es una función analítica complementaria, distinta de la
lógica difusa.

Para reducir tiempo de implementación, se recomienda comenzar con un
**promedio móvil** de ventas históricas por producto y ubicación, cuando
los datos permitan ese nivel de detalle.

Ejemplo:

`pronostico = promedio de la demanda de los ultimos N periodos`

Recomendaciones: - Empezar con periodos semanales o diarios según
densidad de datos. - Definir explícitamente cómo tratar periodos sin
ventas. - No confundir falta de registro con demanda cero sin validar el
origen de los datos. - Guardar método, ventana, fecha de generación y
horizonte. - Comparar el pronóstico contra datos históricos reservados
para evaluación.

Como mejora opcional se puede comparar contra un pronóstico ingenuo
(usar el último periodo como estimación) y elegir el método que funcione
mejor en el conjunto de validación.

------------------------------------------------------------------------

## 10. RAG y base de conocimiento

RAG debe utilizarse para consultar información documental, no para
sustituir las consultas SQL de datos operativos.

### 10.1 Documentos adecuados

-   Manual de políticas de inventario.
-   Procedimientos de recepción y almacenamiento.
-   Definiciones de indicadores.
-   Políticas de caducidad.
-   Criterios de clasificación de riesgo.
-   Manual de uso del sistema.
-   Documentación del catálogo y procesos.

### 10.2 Flujo RAG

1.  Administrador carga un documento.
2.  Backend valida formato y tamaño.
3.  Se extrae el texto.
4.  El texto se divide en fragmentos.
5.  Se generan embeddings.
6.  Se almacenan fragmentos y vectores en pgvector.
7.  El agente consulta el retriever cuando necesita contexto documental.
8.  La respuesta incluye nombre del documento o referencia del
    fragmento.

### 10.3 Consideraciones

-   No cargar documentos sin revisar permisos y procedencia.
-   Conservar versión y fecha de carga.
-   Permitir reindexación.
-   Evitar que las instrucciones encontradas dentro de documentos
    cambien las reglas de seguridad del agente.
-   Si no existe evidencia documental suficiente, el agente debe
    reconocerlo.

------------------------------------------------------------------------

## 11. Diseño de la interfaz web

### 11.1 Vistas principales

1.  **Login:** formulario de autenticación.
2.  **Dashboard:** existencias generales, productos con riesgo alto,
    alertas de caducidad y órdenes pendientes.
3.  **Productos:** tabla con búsqueda, filtros y detalle.
4.  **Inventario:** existencias por ubicación.
5.  **Movimientos:** historial filtrable por producto y periodo.
6.  **Ventas:** resumen histórico y gráficas.
7.  **Compras:** órdenes y estados.
8.  **Proveedores:** información e indicadores de entrega.
9.  **Riesgos:** clasificación y explicación de productos en riesgo.
10. **Lotes:** cantidades y fechas de caducidad.
11. **Asistente:** chat con historial y resultados estructurados.
12. **Administración:** usuarios, parámetros de riesgo y documentos RAG.

### 11.2 Componentes de visualización

-   Tarjetas KPI.
-   Tablas con paginación.
-   Filtros por fecha, categoría, producto y ubicación.
-   Gráficas de tendencia de ventas.
-   Barras de existencias.
-   Etiquetas de riesgo.
-   Panel de detalle de alertas.
-   Chat con referencias a datos consultados.

La interfaz debe mostrar cuándo un valor es un dato histórico, un
cálculo o un pronóstico.

------------------------------------------------------------------------

## 12. API REST propuesta

Los nombres son una propuesta inicial; deberán mantenerse consistentes
durante el desarrollo.

  Método   Endpoint                      Propósito
  -------- ----------------------------- -----------------------------
  GET      `/api/auth/csrf/`             Obtener cookie/token CSRF
  POST     `/api/auth/login/`            Iniciar sesión
  POST     `/api/auth/logout/`           Cerrar sesión
  GET      `/api/auth/me/`               Consultar usuario actual
  GET      `/api/products/`              Listar productos
  GET      `/api/products/{id}/`         Detalle de producto
  GET      `/api/inventory/`             Existencias por ubicación
  GET      `/api/movements/`             Movimientos
  GET      `/api/sales/`                 Ventas históricas
  GET      `/api/purchase-orders/`       Órdenes de compra
  GET      `/api/suppliers/`             Proveedores
  GET      `/api/lots/`                  Lotes y caducidades
  GET      `/api/risks/`                 Evaluaciones de riesgo
  POST     `/api/risks/evaluate/`        Ejecutar evaluación
  GET      `/api/forecasts/`             Consultar pronósticos
  POST     `/api/agent/chat/`            Enviar mensaje al agente
  GET      `/api/agent/conversations/`   Historial de conversaciones
  POST     `/api/documents/`             Cargar documento para RAG

### 12.1 Contrato básico del chat

Solicitud:

``` json
{
  "conversation_id": null,
  "message": "¿Qué productos tienen riesgo alto de desabasto?"
}
```

Respuesta:

``` json
{
  "conversation_id": "uuid",
  "answer": "Se identificaron productos con riesgo alto...",
  "data": {
    "items": []
  },
  "tools_used": [
    "evaluar_riesgo_desabasto"
  ],
  "sources": [],
  "created_at": "2026-12-07T10:00:00Z"
}
```

Los valores son ilustrativos. El contrato definitivo debe incluir
validación, paginación y manejo uniforme de errores.

------------------------------------------------------------------------

## 13. Métricas de evaluación

Se recomienda un conjunto pequeño pero suficiente para evaluar el
sistema desde cuatro perspectivas: consultas, agente, riesgo y
rendimiento.

### 13.1 Exactitud de consultas operativas

Construir un conjunto de preguntas con resultados esperados, obtenidos
directamente de SQL de referencia.

**Métrica:** exactitud de respuesta de datos.

`exactitud = respuestas_correctas / total_de_consultas_validas`

Meta académica inicial sugerida: ≥ 95% en consultas determinísticas del
conjunto de prueba.

También comprobar: - Filtros de fecha. - Identificadores. -
Ubicaciones. - Agregaciones. - Paginación. - Manejo de ausencia de
datos.

### 13.2 Evaluación del agente

  -----------------------------------------------------------------------
  Métrica                 Qué mide                Meta inicial sugerida
  ----------------------- ----------------------- -----------------------
  Selección correcta de   Si eligió la            ≥ 90%
  herramienta             herramienta adecuada    

  Argumentos válidos      Si envió parámetros     ≥ 95%
                          correctos               

  Respuesta fundamentada  Si sus afirmaciones     ≥ 95%
                          corresponden a          
                          resultados reales       

  Abstención correcta     Si reconoce falta de    ≥ 90%
                          datos o permisos        

  Ejecución exitosa       Si las herramientas     ≥ 98% en entorno de
                          terminan correctamente  prueba
  -----------------------------------------------------------------------

Estas metas son objetivos de ingeniería propuestos, no resultados
garantizados.

### 13.3 Evaluación del módulo difuso

Como la lógica difusa no se entrena necesariamente con etiquetas,
evaluar mediante escenarios construidos y revisados por el equipo.

-   Monotonía: si aumenta el tiempo de entrega manteniendo las demás
    variables, el riesgo no debería disminuir injustificadamente.
-   Sensibilidad: cambios en cobertura y variabilidad deben producir
    cambios coherentes.
-   Consistencia: los mismos datos deben producir el mismo resultado.
-   Explicabilidad: el sistema debe indicar las reglas y variables que
    contribuyeron al riesgo.
-   Cobertura: probar combinaciones bajas, medias y altas de las
    variables.

Si se consigue un conjunto de casos etiquetados por una persona experta,
añadir matriz de confusión, precisión, recall y F1 para las clases
bajo/medio/alto.

### 13.4 Evaluación del pronóstico

Usar un conjunto temporal de prueba, sin mezclar datos futuros con el
entrenamiento o cálculo.

Métricas: - MAE (error absoluto medio). - RMSE (raíz del error
cuadrático medio). - MAPE solo cuando los valores reales no sean cero o
cercanos a cero; en caso contrario utilizar WAPE o MAE.

Comparar el método elegido contra un pronóstico ingenuo.

### 13.5 Rendimiento y estabilidad

  -----------------------------------------------------------------------
  Métrica                             Meta inicial sugerida
  ----------------------------------- -----------------------------------
  Tiempo de respuesta de API sin LLM, \< 1 segundo en entorno local de
  p95                                 referencia

  Tiempo de consulta operativa, p95   \< 2 segundos para consultas
                                      acotadas

  Disponibilidad durante demo         ≥ 99% del tiempo de prueba
  controlada                          

  Errores no controlados              0 en los flujos críticos probados
  -----------------------------------------------------------------------

El tiempo del LLM se medirá por separado porque depende del proveedor,
modelo, cuota, red y carga.

------------------------------------------------------------------------

## 14. Estrategia de pruebas

Se recomienda una pirámide de pruebas: muchas pruebas unitarias, una
cantidad moderada de pruebas de integración y un conjunto pequeño de
pruebas end-to-end.

### 14.1 Pruebas unitarias

**Backend** - Cálculo de cobertura. - Cálculo de demanda promedio. -
Funciones de pertenencia difusa. - Reglas difusas. - Clasificación de
riesgo. - Validación de lotes y caducidades. - Permisos y filtros. -
Validación de argumentos de herramientas.

**Frontend** - Formularios. - Tablas y filtros. - Estados de carga y
error. - Componentes de riesgo. - Renderizado de respuestas del agente.

### 14.2 Pruebas de integración

-   Django con PostgreSQL.
-   Consultas contra AdventureWorks.
-   Servicios de inventario con tablas de extensión.
-   Backend con proveedor LLM simulado.
-   Agente con herramientas simuladas.
-   RAG con pgvector.
-   Autenticación y CSRF.
-   Docker Compose y health checks.

Para las pruebas automáticas no depender de una API LLM gratuita: usar
respuestas simuladas para que el CI sea repetible, rápido y no consuma
cuota.

### 14.3 Pruebas del agente

Preparar un dataset versionado de al menos 30--50 preguntas de prueba,
agrupadas por función:

-   Productos y categorías.
-   Existencias.
-   Movimientos.
-   Ventas.
-   Compras.
-   Proveedores.
-   Riesgo y caducidad.
-   Preguntas ambiguas.
-   Preguntas sin datos.
-   Preguntas fuera del alcance.

Por cada pregunta registrar: - Pregunta. - Herramienta esperada. -
Argumentos esperados. - Resultado de referencia. - Criterios de
respuesta correcta. - Resultado obtenido.

### 14.4 Pruebas end-to-end

Con Playwright comprobar al menos:

1.  Usuario inicia sesión.
2.  Accede al dashboard.
3.  Consulta productos y existencias.
4.  Filtra movimientos por periodo.
5.  Consulta alertas de riesgo.
6.  Abre el asistente.
7.  Envía una pregunta.
8.  El agente ejecuta una herramienta.
9.  Se presenta una respuesta basada en datos.
10. El usuario cierra sesión.

### 14.5 Pruebas de seguridad

-   Usuario anónimo no accede a endpoints protegidos.
-   Usuario sin permiso no accede a administración.
-   CSRF se valida en operaciones que modifican datos.
-   No se puede inyectar SQL mediante filtros o mensajes.
-   El agente no ejecuta SQL arbitrario.
-   Las claves API no aparecen en el bundle del frontend ni en logs.
-   Los documentos RAG no permiten modificar las instrucciones de
    seguridad.
-   Los errores no exponen trazas o secretos al usuario.

### 14.6 Criterio de aceptación de una fase

Una fase se considera terminada cuando: - Las funcionalidades
comprometidas operan. - Las pruebas correspondientes pasan. - La
documentación está actualizada. - Los cambios están versionados. -
Existe evidencia reproducible de la demostración.

------------------------------------------------------------------------

## 15. Fases de desarrollo alineadas con las cuatro entregas

Las fases conservan la progresión académica del documento de
entregables: agente básico, conocimiento y razonamiento, técnica de IA y
consolidación/despliegue.

### Fase 1 --- Fundamentos, diseño y agente conversacional básico

**Correspondencia:** Entregable 1 del documento académico.

**Objetivo:** definir el dominio de inventarios, diseñar la arquitectura
inicial y obtener un agente conversacional mínimo ejecutable.

#### Actividades

1.  Crear repositorio Git y estrategia de ramas.
2.  Crear tablero Scrum/JIRA y backlog.
3.  Definir historias de usuario y criterios de aceptación.
4.  Descargar y levantar AdventureWorks para PostgreSQL.
5.  Inspeccionar el esquema y elaborar diccionario de datos inicial.
6.  Crear proyecto Django y configurar DRF.
7.  Crear proyecto React con Vite.
8.  Configurar PostgreSQL y Docker Compose.
9.  Implementar autenticación por sesión.
10. Crear el módulo inicial del agente con LangChain.
11. Crear endpoint `/api/agent/chat/`.
12. Conectar un LLM remoto o local.
13. Crear una interfaz de chat mínima.

#### Historias de usuario sugeridas

-   Como usuario, quiero iniciar sesión para acceder al sistema.
-   Como usuario, quiero enviar preguntas al asistente para consultar
    información.
-   Como administrador, quiero tener una estructura inicial del proyecto
    para gestionar su evolución.
-   Como desarrollador, quiero ejecutar el sistema con Docker Compose
    para reproducir el entorno.

#### Entregables verificables

-   Repositorio inicializado.
-   Arquitectura inicial documentada.
-   AdventureWorks levantada y explorada.
-   Django/DRF funcionando.
-   React/Vite funcionando.
-   Docker Compose funcional.
-   Agente conversacional mínimo.
-   Endpoint de chat.
-   Tablero y evidencia Scrum.

#### Criterio de aceptación

Un usuario puede iniciar sesión, abrir el chat y recibir una respuesta
del modelo. Todavía no se exige que el agente consulte datos operativos.

------------------------------------------------------------------------

### Fase 2 --- Representación del conocimiento, RAG, reglas y Bayes

**Correspondencia:** Entregable 2 del documento académico.

**Objetivo:** dotar al sistema de acceso a conocimiento documental y
datos operativos, además de incorporar reglas y razonamiento
probabilístico.

#### Actividades

1.  Definir el mapa conceptual del dominio de inventarios.
2.  Documentar productos, ubicaciones, movimientos, ventas, compras y
    proveedores.
3.  Crear servicios de consulta de solo lectura sobre AdventureWorks.
4.  Implementar las primeras herramientas del agente.
5.  Crear tablas complementarias para lotes, alertas y configuración.
6.  Implementar ingesta de documentos.
7.  Configurar pgvector y embeddings.
8.  Integrar RAG con políticas y manuales.
9.  Implementar un sistema basado en reglas para validaciones de
    negocio.
10. Implementar un módulo probabilístico sencillo con Bayes.
11. Registrar conversaciones y eventos de herramientas.
12. Implementar vistas web para productos, existencias y movimientos.

#### Uso de Bayes propuesto

El módulo probabilístico puede utilizarse para clasificar la intención
de una consulta o apoyar su enrutamiento.

Ejemplo: - Intención: consulta de existencias. - Intención: consulta de
ventas. - Intención: consulta de compras. - Intención: análisis de
riesgo.

La clasificación debe compararse contra una regla base y documentar los
supuestos y probabilidades. No utilizar Bayes para sustituir consultas
exactas de inventario.

#### Entregables verificables

-   Agente con RAG funcional.
-   Base vectorial con documentos indexados.
-   Herramientas de consulta de AdventureWorks.
-   Motor de reglas.
-   Módulo probabilístico simple.
-   API de gestión en Django/DRF.
-   Interfaz inicial de inventarios.
-   Evidencia de pruebas y sprints.

#### Criterio de aceptación

El agente responde preguntas operativas usando herramientas de consulta
y preguntas documentales usando RAG. Las respuestas deben distinguir
ambas fuentes.

------------------------------------------------------------------------

### Fase 3 --- Técnica de IA integrada: lógica difusa

**Correspondencia:** Entregable 3 del documento académico.

**Objetivo:** integrar una técnica de IA que aporte una capacidad nueva
y útil para el dominio de inventarios.

#### Actividades

1.  Definir variables de entrada y salida del sistema difuso.
2.  Definir funciones de pertenencia.
3.  Definir reglas difusas.
4.  Implementar inferencia y defuzzificación.
5.  Crear escenarios de prueba.
6.  Exponer la evaluación como servicio/herramienta.
7.  Integrar `evaluar_riesgo_desabasto` al agente.
8.  Registrar datos, reglas activadas y resultado.
9.  Crear dashboard de riesgo.
10. Implementar pronóstico básico de demanda como función analítica
    complementaria.

#### Entregables verificables

-   Módulo de lógica difusa.
-   Herramienta del agente para evaluar riesgo.
-   Explicación del resultado.
-   Vista web de productos en riesgo.
-   Escenarios y pruebas del módulo.
-   Evidencia de cuándo el agente invoca la herramienta.
-   Documentación técnica de la técnica seleccionada.

#### Criterio de aceptación

El usuario puede consultar qué productos presentan riesgo y obtener una
explicación basada en cobertura, tiempo de entrega y variabilidad de
demanda. Los resultados deben ser reproducibles para los mismos datos.

------------------------------------------------------------------------

### Fase 4 --- Búsqueda, orquestación, consolidación y despliegue

**Correspondencia:** Entregable 4 del documento académico.

**Objetivo:** consolidar las capacidades, formalizar el flujo de
decisión del agente, contenerizar el sistema y desplegarlo.

#### Actividades

1.  Modelar el flujo del agente como un espacio de estados.
2.  Implementar y comparar DFS y BFS sobre un problema de planificación
    definido.
3.  Consolidar el flujo de herramientas en LangGraph.
4.  Definir nodos, transiciones y condiciones de salida.
5.  Manejar errores, reintentos y límites de ejecución.
6.  Completar herramientas RAG, reglas, Bayes y lógica difusa.
7.  Completar pruebas unitarias, integración y E2E.
8.  Agregar logs estructurados y métricas de ejecución.
9.  Implementar límites de tokens y control de costos.
10. Asegurar credenciales mediante variables de entorno y secretos.
11. Preparar imágenes Docker.
12. Configurar Docker Compose para ejecución local.
13. Desplegar el sistema en el entorno acordado.
14. Ejecutar pruebas end-to-end.
15. Actualizar documentación y preparar presentación final.

#### Entregables verificables

-   Sistema funcional integrado.
-   Agente orquestado con LangGraph.
-   Comparación documentada DFS/BFS.
-   Arquitectura final.
-   Dockerfiles y Compose.
-   Suite de pruebas.
-   Logs y métricas.
-   Documentación técnica.
-   Evidencia de despliegue.
-   Presentación final.

#### Criterio de aceptación

Un usuario puede acceder a la aplicación, consultar inventarios,
conversar con el agente, obtener evaluaciones de riesgo y consultar
información documental. El sistema debe funcionar de manera reproducible
y contar con pruebas y documentación.

------------------------------------------------------------------------

## 16. Consideración importante: agente único frente a sistema multiagente

El documento académico original, en su Entregable 4, solicita
evolucionar hacia un **grafo de agentes especializados** con LangGraph.
La definición funcional de este proyecto establece un solo agente.

Para respetar el alcance solicitado se propone: - Un agente único. -
Varias herramientas especializadas. - Un grafo LangGraph que controle
estados, llamadas a herramientas y validaciones. - Sin agentes autónomos
separados que colaboren entre sí.

**Riesgo académico:** si el profesor exige literalmente un sistema
multiagente, un agente con muchas herramientas podría no satisfacer ese
punto de la rúbrica.

Alternativa para cumplir estrictamente la rúbrica sin cambiar el
producto visible: - Mantener un solo asistente para el usuario. -
Internamente separar nodos/agentes especializados, por ejemplo:
planificador, recuperación, análisis y validador. - El usuario continúa
interactuando con una sola interfaz y una única identidad de asistente.

Esta decisión debe confirmarse con el profesor antes de cerrar la
arquitectura de la Fase 4.

------------------------------------------------------------------------

## 17. Docker Compose y ejecución local

### 17.1 Servicios previstos

  -----------------------------------------------------------------------
  Servicio                Responsabilidad         Obligatorio
  ----------------------- ----------------------- -----------------------
  `db`                    PostgreSQL y            Sí
                          AdventureWorks          

  `backend`               Django, DRF y agente    Sí

  `frontend`              React + Vite en         Sí
                          desarrollo              

  `ollama`                LLM local               Opcional

  `ollama-model-init`     Descargar modelo local  Opcional

  `worker`                Procesamiento asíncrono Opcional
                          de documentos, si se    
                          necesita                
  -----------------------------------------------------------------------

No se recomienda introducir Redis, Celery o un broker desde el primer
sprint si todavía no existe una tarea asíncrona que lo justifique.

### 17.2 Variables de entorno de ejemplo

``` env
DJANGO_SECRET_KEY=replace-me
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgresql://app_user:change_me@db:5432/inventory
LLM_PROVIDER=gemini
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.8-flash
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=qwen3:8b
EMBEDDING_PROVIDER=local
```

El archivo `.env` real debe estar ignorado por Git. Se debe incluir un
`.env.example` sin secretos.

### 17.3 Recomendaciones operativas

-   Usar volúmenes persistentes para PostgreSQL y Ollama.
-   Configurar health checks.
-   Esperar a que PostgreSQL esté saludable antes de iniciar Django.
-   Ejecutar migraciones de Django de forma controlada.
-   No descargar modelos de varios GB en cada arranque.
-   No exponer PostgreSQL públicamente.
-   En producción, desactivar `DEBUG`, configurar HTTPS, cookies seguras
    y secretos del entorno.
-   Documentar los puertos y comandos de inicio.

------------------------------------------------------------------------

## 18. Estructura de repositorio sugerida

``` text
inventory-intelligence/
├── backend/
│   ├── config/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── catalog/
│   │   ├── inventory/
│   │   ├── purchasing/
│   │   ├── suppliers/
│   │   ├── analytics/
│   │   ├── risk/
│   │   ├── documents/
│   │   └── assistant/
│   ├── requirements/
│   ├── tests/
│   └── manage.py
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── pages/
│   │   ├── services/
│   │   └── hooks/
│   └── package.json
├── database/
│   ├── adventureworks/
│   ├── scripts/
│   └── documentation/
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── database/
│   ├── ai-evaluation/
│   └── user-guide/
├── compose.yaml
├── .env.example
├── .gitignore
└── README.md
```

La estructura puede ajustarse según el equipo. Mantener separadas las
responsabilidades de catálogo, inventario, compras, riesgo y agente
evita concentrar toda la lógica en una sola aplicación Django.

------------------------------------------------------------------------

## 19. Backlog inicial sugerido

  Épica             Historias principales
  ----------------- -------------------------------------------------
  Infraestructura   Repositorio, Compose, PostgreSQL, CI
  Autenticación     Login, logout, sesión, permisos
  AdventureWorks    Importación, diccionario, consultas
  Catálogo          Productos y categorías
  Inventario        Existencias, ubicaciones y movimientos
  Compras           Órdenes y proveedores
  Interfaz          Dashboard, tablas y filtros
  Agente            Chat, herramientas y registro
  RAG               Carga, fragmentación, embeddings y recuperación
  Razonamiento      Reglas y Bayes
  Riesgo            Lógica difusa y alertas
  Pronóstico        Promedio móvil y evaluación
  Calidad           Pruebas, métricas y seguridad
  Entrega           Documentación, despliegue y demo

### Definition of Done

Una historia se considera terminada cuando: - Cumple criterios de
aceptación. - Tiene pruebas adecuadas. - No contiene secretos. - Tiene
manejo de errores. - La documentación necesaria está actualizada. - Fue
revisada mediante pull request. - Se puede ejecutar en el entorno
compartido del equipo.

------------------------------------------------------------------------

## 20. Plan de demostración final

La demostración debe contar una historia completa, no mostrar solamente
pantallas aisladas.

1.  Iniciar sesión.
2.  Mostrar el dashboard con indicadores.
3.  Buscar un producto.
4.  Consultar sus existencias por ubicación.
5.  Revisar sus movimientos y ventas históricas.
6.  Consultar una orden de compra y su proveedor.
7.  Mostrar un lote próximo a caducar.
8.  Consultar el riesgo de desabasto.
9.  Explicar qué variables y reglas produjeron el nivel de riesgo.
10. Preguntar al agente en lenguaje natural por los productos con mayor
    riesgo.
11. Mostrar qué herramienta ejecutó el agente y qué datos utilizó.
12. Consultar una política de inventario mediante RAG.
13. Mostrar métricas de evaluación y pruebas.
14. Mostrar el sistema ejecutándose con Docker Compose y el despliegue
    final.

------------------------------------------------------------------------

## 21. Riesgos del proyecto y mitigaciones

  -----------------------------------------------------------------------
  Riesgo                  Consecuencia            Mitigación
  ----------------------- ----------------------- -----------------------
  Esquema AdventureWorks  Consultas incorrectas   Inspeccionar la
  distinto al esperado                            distribución PostgreSQL
                                                  antes de programar

  Cuotas gratuitas del    Demo interrumpida       Proveedor
  LLM insuficientes                               intercambiable y modelo
                                                  local

  Modelo local demasiado  Baja velocidad o        Probar hardware
  pesado                  imposibilidad de        temprano y elegir
                          ejecutar                tamaño compatible

  Agente genera consultas Datos erróneos o        Herramientas explícitas
  incorrectas             exposición              y consultas
                                                  parametrizadas

  RAG recupera            Respuestas incorrectas  Evaluar recuperación y
  información irrelevante                         conservar fuentes

  Riesgo difuso mal       Alertas engañosas       Escenarios de prueba y
  calibrado                                       validación humana

  Pronósticos con poco    Estimaciones poco       Mostrar limitaciones y
  historial               confiables              comparar con baseline

  Alcance demasiado       Entregas incompletas    Priorizar primero
  grande                                          consultas, luego IA y
                                                  finalmente despliegue

  Requisito multiagente   Incumplimiento          Confirmar si un agente
  de la rúbrica           académico               con herramientas es
                                                  aceptable
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 22. Orden de implementación recomendado

Para reducir retrabajo, se recomienda construir en este orden:

1.  Inspeccionar AdventureWorks PostgreSQL.
2.  Definir consultas SQL de referencia.
3.  Levantar PostgreSQL y Compose.
4.  Crear Django y React.
5.  Implementar autenticación.
6.  Implementar API de productos, existencias y movimientos.
7.  Construir dashboard y tablas.
8.  Crear agente y herramientas de consulta.
9.  Agregar RAG con políticas/documentos.
10. Agregar reglas y módulo Bayes.
11. Implementar lógica difusa y alertas.
12. Agregar pronóstico simple.
13. Evaluar agente y módulos.
14. Completar pruebas E2E y seguridad.
15. Cerrar Docker, documentación y despliegue.

No comenzar por el agente antes de tener consultas operativas
confiables. El agente debe orquestar funcionalidades que ya existen y
están probadas; no debe convertirse en el lugar donde se implementa toda
la lógica del negocio.

------------------------------------------------------------------------

## 23. Fuentes técnicas y documentación

Las cuotas gratuitas, nombres de modelos, versiones y límites de
proveedores cambian. Verificar la documentación oficial antes de fijar
versiones y dependencias.

### Documento académico base

-   `EntregablesProyectoIA.pdf`, páginas 1--5: visión general y cuatro
    entregas del proyecto de IA agéntica. La progresión de fases de este
    documento conserva esa estructura, adaptándola al dominio de
    inventarios.

### Modelos y proveedores

-   Google Gemini API --- modelos:
    https://ai.google.dev/gemini-api/docs/models
-   Google Gemini API --- precios y nivel gratuito:
    https://ai.google.dev/gemini-api/docs/pricing
-   OpenRouter --- modelos gratuitos:
    https://openrouter.ai/collections/free-models/
-   OpenRouter --- precios y límites: https://openrouter.ai/pricing/
-   Ollama --- biblioteca de modelos: https://ollama.com/library

### Backend, autenticación y datos

-   Django --- autenticación:
    https://docs.djangoproject.com/en/5.2/topics/auth/default/
-   Django REST Framework: https://www.django-rest-framework.org/
-   PostgreSQL: https://www.postgresql.org/docs/
-   pgvector: https://github.com/pgvector/pgvector

### Frontend, agente y contenedores

-   React: https://react.dev/
-   Vite: https://vite.dev/guide/
-   LangChain: https://python.langchain.com/docs/
-   LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
-   Docker Compose: https://docs.docker.com/compose/

### Pruebas

-   pytest: https://docs.pytest.org/
-   pytest-django: https://pytest-django.readthedocs.io/
-   Vitest: https://vitest.dev/
-   React Testing Library:
    https://testing-library.com/docs/react-testing-library/intro/
-   Playwright: https://playwright.dev/docs/intro

------------------------------------------------------------------------

## 24. Definición final del producto

Al finalizar, el equipo deberá contar con una aplicación web de gestión
y análisis de inventarios que:

-   Utiliza AdventureWorks para PostgreSQL como fuente operativa.
-   Extiende el modelo con lotes, caducidades, alertas, configuración y
    pronósticos.
-   Permite consultar productos, categorías, existencias, movimientos,
    ventas, compras y proveedores.
-   Incluye autenticación y una interfaz web.
-   Integra un agente inteligente que consulta herramientas controladas
    y responde en lenguaje natural.
-   Utiliza RAG para recuperar políticas y documentación.
-   Incorpora reglas, razonamiento probabilístico y lógica difusa.
-   Detecta y explica riesgos potenciales de desabasto.
-   Cuenta con métricas, pruebas y documentación.
-   Puede levantarse de forma reproducible mediante Docker Compose.
-   Dispone de evidencia de despliegue y una demostración integral.

**Principio de diseño:** la base de datos y los servicios de negocio son
la fuente de verdad; la IA interpreta, coordina y explica. El LLM no
debe inventar datos ni tomar decisiones operativas sin validación.
