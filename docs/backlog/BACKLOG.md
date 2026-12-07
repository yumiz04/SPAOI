# Backlog — Equipo Astro (SPAOI)

Generado desde `backlog.json`. Fases = entregas académicas.

## E01 · Infraestructura y repositorio

### H01 · Repositorio limpio con estructura base y estrategia de ramas  
**Responsable:** Amado · **Fase:** 1 · **Puntos:** 3 · **Prioridad:** Highest

_Como equipo, quiero un repositorio limpio con la estructura base y una estrategia de ramas para trabajar en paralelo sin conflictos._

**Criterios de aceptación**

- El código anterior queda archivado en el tag legacy-v0 y eliminado de main
- Existen backend/, frontend/, database/, docs/, compose.yaml, .env.example, .gitignore y README
- main y develop protegidas; PR con plantilla y al menos una revisión
- AGENTS.md, opencode.json y docs/GUIA_DESARROLLO.md versionados

**Subtareas**

- [ ] Archivar código previo en tag legacy-v0 y limpiar main — Amado
- [ ] Crear estructura de carpetas, .gitignore, .env.example y README base — Amado
- [ ] Configurar ramas main/develop, protección, plantilla de PR y CODEOWNERS — Amado
- [ ] Versionar AGENTS.md, opencode.json, guía de desarrollo y especificación — Amado

### H02 · Entorno reproducible con Docker Compose  
**Responsable:** Amado · **Fase:** 1 · **Puntos:** 5 · **Prioridad:** Highest

_Como desarrollador, quiero levantar todo el sistema con Docker Compose para reproducir el mismo entorno en cualquier equipo._

**Criterios de aceptación**

- docker compose up --build levanta db, backend y frontend en limpio
- PostgreSQL con pgvector, volumen persistente y healthcheck; backend espera a db saludable
- Servicios ollama y ollama-model-init en un perfil opcional
- Puertos y comandos documentados en el README

**Subtareas**

- [ ] Servicio db: PostgreSQL 16 + pgvector con volumen y healthcheck — Amado
- [ ] Servicio backend con migraciones controladas y depends_on saludable — Amado
- [ ] Servicio frontend (Vite dev) con proxy /api hacia backend — Amado
- [ ] Perfil opcional ollama + ollama-model-init con volumen de modelos — Amado
- [ ] Documentar puertos, variables y comandos de arranque — Amado

### H03 · Integración continua en GitHub Actions  
**Responsable:** Amado · **Fase:** 1 · **Puntos:** 3 · **Prioridad:** High

_Como equipo, quiero que cada PR se valide automáticamente para no integrar código roto._

**Criterios de aceptación**

- Workflow backend: ruff + pytest con servicio PostgreSQL
- Workflow frontend: lint, typecheck, vitest y build
- Escaneo de secretos en cada PR
- Los checks son obligatorios para fusionar a develop

**Subtareas**

- [ ] Workflow backend: ruff + pytest con servicio postgres — Amado
- [ ] Workflow frontend: lint, typecheck, vitest y build — Amado
- [ ] Escaneo de secretos (gitleaks) y checks obligatorios — Amado

## E02 · AdventureWorks y modelo de datos

### H04 · AdventureWorks importada, inspeccionada y documentada  
**Responsable:** Amado · **Fase:** 1 · **Puntos:** 5 · **Prioridad:** Highest

_Como desarrollador, quiero AdventureWorks para PostgreSQL importada y documentada para construir consultas correctas._

**Criterios de aceptación**

- La base se importa automáticamente al crear el contenedor db
- Diccionario de datos reducido de las tablas usadas en docs/database
- SQL de referencia con resultado esperado para los 11 casos de uso del agente
- Usuario aw_reader con permisos solo de lectura

**Subtareas**

- [ ] Script de importación de AdventureWorks en database/adventureworks — Amado
- [ ] Inspeccionar esquemas, PK/FK y rango de fechas del dump — Amado
- [ ] Redactar diccionario de datos reducido (docs/database) — Amado
- [ ] SQL de referencia y resultados esperados por caso de uso — Amado
- [ ] Crear usuario aw_reader de solo lectura — Amado

### H05 · Modelos de lectura de AdventureWorks y tablas de extensión  
**Responsable:** Iván · **Fase:** 2 · **Puntos:** 5 · **Prioridad:** High

_Como sistema, quiero modelos de solo lectura de AdventureWorks y tablas propias para lo que AdventureWorks no representa._

**Criterios de aceptación**

- Modelos AW con managed=False sin migraciones sobre esas tablas
- Tablas app_lote, app_alerta, app_configuracion_riesgo, app_pronostico y app_evaluacion_riesgo en el esquema app
- Restricciones CHECK e índices en product_id, location_id, fechas y estados
- Pruebas de restricciones y migraciones

**Subtareas**

- [ ] Modelos unmanaged de AdventureWorks (producto, inventario, ventas, compras) — Iván
- [ ] Modelos de lotes, alertas y configuración de riesgo con CHECK e índices — Iván
- [ ] Modelos de pronóstico y evaluación de riesgo — Iván
- [ ] Conexión de solo lectura (aw_reader) para AdventureWorks — Iván
- [ ] Pruebas de migraciones y restricciones — Iván

## E03 · Autenticación y permisos

### H06 · Backend Django con autenticación por sesión  
**Responsable:** Iván · **Fase:** 1 · **Puntos:** 5 · **Prioridad:** Highest

_Como usuario, quiero iniciar y cerrar sesión para acceder al sistema de forma segura._

**Criterios de aceptación**

- Proyecto Django + DRF con settings base/dev/test/prod
- Endpoints /api/auth/csrf, /login, /logout y /me con SessionAuthentication y CSRF
- Grupos administrador, encargado y analista creados por comando setup_roles
- Pruebas: anónimo recibe 403, CSRF validado, permisos por rol

**Subtareas**

- [ ] Crear proyecto Django + DRF con settings por entorno — Iván
- [ ] Endpoints csrf, login, logout y me con sesión — Iván
- [ ] Grupos, permisos y comando setup_roles — Iván
- [ ] Pruebas de autenticación, CSRF y permisos — Iván

### H07 · Login web y rutas protegidas  
**Responsable:** Estefanía · **Fase:** 1 · **Puntos:** 5 · **Prioridad:** Highest

_Como usuario, quiero una pantalla de inicio de sesión y que las páginas estén protegidas._

**Criterios de aceptación**

- Proyecto React + Vite + TypeScript con MUI y React Router
- Cliente HTTP con cookies de sesión y cabecera X-CSRFToken; nada en localStorage
- Rutas protegidas redirigen a /login; logout limpia la sesión
- Layout principal con menú lateral y usuario actual

**Subtareas**

- [ ] Crear proyecto React + Vite + TS con MUI, Router y TanStack Query — Estefanía
- [ ] apiClient con credentials include y X-CSRFToken — Estefanía
- [ ] Pantalla de login, AuthContext, ProtectedRoute y logout — Estefanía
- [ ] Layout principal (menú lateral, encabezado) — Estefanía
- [ ] Pruebas Vitest del flujo de login — Estefanía

## E04 · API de consultas operativas

### H08 · API de productos y categorías  
**Responsable:** Iván · **Fase:** 2 · **Puntos:** 3 · **Prioridad:** High

_Como encargado de inventario, quiero consultar productos y categorías para conocer el catálogo._

**Criterios de aceptación**

- GET /api/products/ con búsqueda, filtro por categoría y paginación
- GET /api/products/{id}/ con detalle, categoría y unidad
- Resultados coinciden con el SQL de referencia
- Contrato documentado en docs/api

**Subtareas**

- [ ] Selectores y servicio de catálogo — Iván
- [ ] Endpoints de lista y detalle con filtros y paginación — Iván
- [ ] Pruebas contra SQL de referencia y documentación del contrato — Iván

### H09 · API de existencias por ubicación y movimientos  
**Responsable:** Iván · **Fase:** 2 · **Puntos:** 5 · **Prioridad:** High

_Como encargado de inventario, quiero consultar existencias por ubicación y movimientos por periodo._

**Criterios de aceptación**

- GET /api/inventory/ filtrable por producto y ubicación
- GET /api/movements/ filtrable por producto y periodo, con periodo máximo
- Límite de filas y validación de parámetros (400 claro si son inválidos)
- Pruebas de filtros de fecha, ubicaciones y ausencia de datos

**Subtareas**

- [ ] Endpoint de existencias por producto y ubicación — Iván
- [ ] Endpoint de movimientos con periodo máximo — Iván
- [ ] Validación de parámetros y límites de filas — Iván
- [ ] Pruebas de existencias y movimientos — Iván

### H10 · API de ventas, órdenes de compra y proveedores  
**Responsable:** Iván · **Fase:** 2 · **Puntos:** 5 · **Prioridad:** High

_Como analista, quiero consultar ventas históricas, órdenes de compra y proveedores._

**Criterios de aceptación**

- GET /api/sales/ agregado por periodo y producto
- GET /api/purchase-orders/ con estado y filtro de pendientes
- GET /api/suppliers/ con tiempo promedio de entrega
- Pruebas contra SQL de referencia

**Subtareas**

- [ ] Endpoint de ventas agregadas por periodo y producto — Iván
- [ ] Endpoint de órdenes de compra y estados — Iván
- [ ] Endpoint de proveedores con tiempo promedio de entrega — Iván
- [ ] Pruebas de ventas, compras y proveedores — Iván

### H11 · Registro y consulta de lotes y caducidades  
**Responsable:** Amado · **Fase:** 2 · **Puntos:** 3 · **Prioridad:** Medium

_Como administrador, quiero registrar lotes con fecha de caducidad para detectar productos próximos a caducar._

**Criterios de aceptación**

- CRUD /api/lots/ (escritura solo administrador)
- Alertas por caducidad próxima con umbral de días configurable
- Comando seed_lots con datos de demostración
- No se infiere caducidad cuando no está registrada

**Subtareas**

- [ ] Endpoints de lotes con permisos por rol — Amado
- [ ] Generación de alertas de caducidad con umbral configurable — Amado
- [ ] Comando seed_lots para la demo — Amado
- [ ] Pruebas de lotes y alertas — Amado

## E05 · Interfaz web de inventarios

### H12 · Vistas de productos y existencias  
**Responsable:** Estefanía · **Fase:** 2 · **Puntos:** 5 · **Prioridad:** High

_Como usuario, quiero ver el catálogo de productos y sus existencias por ubicación en la web._

**Criterios de aceptación**

- Tabla paginada de productos con búsqueda y filtros
- Detalle de producto con existencias por ubicación (barras)
- Vista de inventario por ubicación
- Estados de carga, error y vacío con pruebas

**Subtareas**

- [ ] Página Productos: tabla paginada, búsqueda y filtros — Estefanía
- [ ] Detalle de producto con existencias por ubicación — Estefanía
- [ ] Página Inventario por ubicación — Estefanía
- [ ] Pruebas de componentes de catálogo e inventario — Estefanía

### H13 · Vistas de movimientos, ventas, compras, proveedores y lotes  
**Responsable:** Estefanía · **Fase:** 2 · **Puntos:** 8 · **Prioridad:** Medium

_Como analista, quiero consultar movimientos, ventas, compras, proveedores y lotes desde la web._

**Criterios de aceptación**

- Movimientos filtrables por producto y periodo
- Ventas con gráfica de tendencia
- Compras con estado y proveedores con indicadores de entrega
- Lotes con caducidad próxima resaltada

**Subtareas**

- [ ] Página Movimientos con filtros de producto y periodo — Estefanía
- [ ] Página Ventas con gráfica de tendencia — Estefanía
- [ ] Páginas Compras y Proveedores — Estefanía
- [ ] Página Lotes con caducidad próxima resaltada — Estefanía

### H14 · Dashboard con indicadores y alertas  
**Responsable:** Estefanía · **Fase:** 3 · **Puntos:** 5 · **Prioridad:** Medium

_Como usuario, quiero un panel principal con indicadores, alertas, riesgos y órdenes pendientes._

**Criterios de aceptación**

- GET /api/dashboard/summary con KPIs consolidados
- Tarjetas KPI, alertas de caducidad, productos en riesgo alto y órdenes pendientes
- Cada valor etiquetado como Histórico, Cálculo o Pronóstico

**Subtareas**

- [ ] Endpoint /api/dashboard/summary — Iván
- [ ] Tarjetas KPI y paneles de alertas, riesgos y órdenes — Estefanía
- [ ] Etiquetas Histórico / Cálculo / Pronóstico — Estefanía

## E06 · Agente conversacional

### H15 · Agente conversacional mínimo y endpoint de chat  
**Responsable:** Iván · **Fase:** 1 · **Puntos:** 5 · **Prioridad:** Highest

_Como usuario, quiero enviar preguntas al asistente y recibir una respuesta del modelo._

**Criterios de aceptación**

- Interfaz de proveedor LLM seleccionable con LLM_PROVIDER (gemini, ollama, openrouter, fake)
- App assistant con LangChain y system prompt con las reglas del agente
- POST /api/agent/chat/ con el contrato de la especificación (§12.1), requiere sesión
- Proveedor fake para pruebas automáticas sin consumir cuota

**Subtareas**

- [ ] Interfaz LLMProvider y adaptadores gemini/ollama/openrouter/fake — Iván
- [ ] App assistant con LangChain y system prompt de reglas — Iván
- [ ] Endpoint POST /api/agent/chat/ con contrato y validación — Iván
- [ ] Pruebas del endpoint con proveedor fake — Iván

### H16 · Interfaz de chat del asistente  
**Responsable:** Estefanía · **Fase:** 1 · **Puntos:** 5 · **Prioridad:** Highest

_Como usuario, quiero una interfaz de chat con historial para conversar con el asistente._

**Criterios de aceptación**

- Lista de mensajes, caja de texto e indicador de carga
- Respuestas en Markdown con tablas, herramientas usadas y fuentes
- Historial de conversaciones desde /api/agent/conversations/
- Pruebas de renderizado y estados de error

**Subtareas**

- [ ] Vista Asistente: mensajes, composer e indicador de carga — Estefanía
- [ ] Render Markdown, herramientas usadas y fuentes — Estefanía
- [ ] Panel de historial de conversaciones — Estefanía
- [ ] Pruebas Vitest del chat — Estefanía

### H17 · Herramientas de consulta operativa del agente  
**Responsable:** Iván · **Fase:** 2 · **Puntos:** 8 · **Prioridad:** High

_Como usuario, quiero que el agente consulte datos reales mediante herramientas autorizadas._

**Criterios de aceptación**

- Herramientas buscar_productos, consultar_existencias, consultar_movimientos, consultar_ventas, consultar_ordenes_compra, consultar_proveedores y consultar_lotes
- Argumentos validados con Pydantic; llaman a services/selectors, nunca a SQL
- Prueba de arquitectura que impide importar ORM o SQL en herramientas
- El agente pide aclaración si falta un dato indispensable e informa ausencia de resultados o fallos

**Subtareas**

- [ ] Herramientas buscar_productos, consultar_existencias y consultar_movimientos — Iván
- [ ] Herramientas de ventas, órdenes de compra, proveedores y lotes — Iván
- [ ] Prueba de arquitectura: herramientas sin ORM/SQL — Iván
- [ ] Manejo de aclaraciones, errores y resultados vacíos — Iván

### H18 · Registro de conversaciones y auditoría del agente  
**Responsable:** Iván · **Fase:** 2 · **Puntos:** 3 · **Prioridad:** Medium

_Como administrador, quiero que se registren conversaciones y llamadas a herramientas para auditar al agente._

**Criterios de aceptación**

- Modelos app_conversacion, app_mensaje y app_evento_agente
- Se guarda herramienta, argumentos y resultado resumidos y duración, sin secretos
- Consulta desde el admin de Django

**Subtareas**

- [ ] Modelos de conversación, mensaje y evento de agente — Iván
- [ ] Registro de llamadas a herramientas con duración — Iván
- [ ] Admin de Django y pruebas de auditoría — Iván

## E07 · RAG y base de conocimiento

### H19 · Carga e indexación de documentos (RAG)  
**Responsable:** Estefanía · **Fase:** 2 · **Puntos:** 8 · **Prioridad:** High

_Como administrador, quiero cargar documentos de políticas para que el agente pueda consultarlos._

**Criterios de aceptación**

- pgvector habilitado; modelos app_documento y app_fragmento_documento
- POST /api/documents/ valida formato y tamaño, guarda versión y fecha
- Extracción, fragmentación y embeddings con EMBEDDING_PROVIDER configurable
- Pantalla de administración para cargar y reindexar documentos

**Subtareas**

- [ ] Habilitar pgvector y modelos de documento y fragmento — Estefanía
- [ ] Endpoint de carga con validación de formato y tamaño — Estefanía
- [ ] Extracción, chunking y generación de embeddings — Estefanía
- [ ] Pantalla de administración de documentos — Estefanía

### H20 · Respuestas documentales con fuentes (RAG en el agente)  
**Responsable:** Estefanía · **Fase:** 2 · **Puntos:** 5 · **Prioridad:** High

_Como usuario, quiero que el agente responda preguntas sobre políticas citando el documento de origen._

**Criterios de aceptación**

- Herramienta buscar_politicas_inventario sobre el retriever pgvector
- Respuestas con nombre del documento o referencia del fragmento
- Instrucciones dentro de documentos no alteran las reglas del agente
- Documentos base redactados: políticas, caducidad y definiciones de indicadores

**Subtareas**

- [ ] Retriever pgvector y herramienta buscar_politicas_inventario — Estefanía
- [ ] Redactar documentos base de políticas e indicadores — Estefanía
- [ ] Defensa contra instrucciones inyectadas en documentos — Estefanía
- [ ] Pruebas de recuperación (top-k) y citación — Estefanía

## E08 · Razonamiento: reglas y Bayes

### H21 · Motor de reglas de negocio  
**Responsable:** Amado · **Fase:** 2 · **Puntos:** 3 · **Prioridad:** Medium

_Como encargado de inventario, quiero que el sistema aplique reglas de negocio para detectar situaciones anómalas._

**Criterios de aceptación**

- Reglas documentadas: lote vencido, existencia bajo mínimo, orden de compra atrasada
- Motor de reglas reutilizable por servicios y herramientas
- Pruebas por regla

**Subtareas**

- [ ] Definir y documentar reglas de negocio — Amado
- [ ] Implementar motor de reglas y servicio de evaluación — Amado
- [ ] Pruebas unitarias por regla — Amado

### H22 · Clasificador bayesiano de intención  
**Responsable:** Estefanía · **Fase:** 2 · **Puntos:** 5 · **Prioridad:** Medium

_Como sistema, quiero clasificar la intención de la consulta con Bayes para apoyar el enrutamiento del agente._

**Criterios de aceptación**

- Dataset etiquetado de intenciones (existencias, ventas, compras, riesgo, documental)
- Naive Bayes comparado contra una regla base con exactitud y matriz de confusión
- Supuestos y probabilidades documentados
- El resultado se usa como pista de enrutamiento, nunca sustituye consultas exactas

**Subtareas**

- [ ] Dataset etiquetado de intenciones — Estefanía
- [ ] Entrenar Naive Bayes y regla base comparativa — Estefanía
- [ ] Métricas y documento de supuestos — Estefanía
- [ ] Integrar clasificador como pista del agente — Iván

## E09 · Riesgo difuso y pronóstico

### H23 · Evaluación de riesgo de desabasto con lógica difusa  
**Responsable:** Iván · **Fase:** 3 · **Puntos:** 8 · **Prioridad:** Highest

_Como encargado de inventario, quiero conocer el riesgo de desabasto por producto y ubicación con una explicación._

**Criterios de aceptación**

- Entradas: cobertura, tiempo de entrega y coeficiente de variación (casos indefinidos tratados)
- Funciones de pertenencia, reglas de la §8.4, inferencia y defuzzificación con scikit-fuzzy
- Salida: score 0-100, nivel, variables, reglas activadas, datos faltantes y fecha
- Escenarios de monotonía, sensibilidad y consistencia en verde
- Endpoints /api/risks/ y /api/risks/evaluate/ y herramienta evaluar_riesgo_desabasto

**Subtareas**

- [ ] Cálculo de cobertura, tiempo de entrega y CV — Iván
- [ ] Funciones de pertenencia, reglas y defuzzificación — Iván
- [ ] Salida explicable y persistencia en app_evaluacion_riesgo — Iván
- [ ] Escenarios de prueba: monotonía, sensibilidad y consistencia — Iván
- [ ] Endpoints de riesgo y herramienta evaluar_riesgo_desabasto — Iván

### H24 · Pronóstico de demanda por promedio móvil  
**Responsable:** Amado · **Fase:** 3 · **Puntos:** 5 · **Prioridad:** Medium

_Como analista, quiero una estimación sencilla de la demanda futura como apoyo exploratorio._

**Criterios de aceptación**

- Promedio móvil y pronóstico ingenuo por producto
- Se guarda método, ventana, horizonte y fecha de generación
- Evaluación MAE, RMSE y WAPE con conjunto temporal reservado
- GET /api/forecasts/ y herramienta consultar_pronostico

**Subtareas**

- [ ] Servicio de promedio móvil y pronóstico ingenuo — Amado
- [ ] Evaluación MAE/RMSE/WAPE con holdout temporal — Amado
- [ ] Endpoint de pronósticos — Amado
- [ ] Herramienta consultar_pronostico en el agente — Iván

### H25 · Vistas de riesgo, pronóstico y parámetros  
**Responsable:** Estefanía · **Fase:** 3 · **Puntos:** 5 · **Prioridad:** High

_Como usuario, quiero ver los productos en riesgo con su explicación y los pronósticos de demanda._

**Criterios de aceptación**

- Tabla de riesgos con etiqueta de nivel y filtros
- Panel de explicación con variables y reglas activadas
- Gráfica de pronóstico marcada como estimación
- Pantalla de administración de parámetros de riesgo

**Subtareas**

- [ ] Página Riesgos con etiquetas de nivel y filtros — Estefanía
- [ ] Panel de explicación del riesgo — Estefanía
- [ ] Vista de pronóstico de demanda — Estefanía
- [ ] Administración de parámetros de riesgo — Estefanía

## E10 · Orquestación LangGraph y búsqueda

### H26 · Agente orquestado con LangGraph  
**Responsable:** Iván · **Fase:** 4 · **Puntos:** 8 · **Prioridad:** High

_Como equipo, quiero el flujo del agente modelado como grafo de estados con límites y manejo de errores._

**Criterios de aceptación**

- Nodos definidos (interpretar, planificar, ejecutar herramienta, validar, responder) con transiciones y condiciones de salida
- Límites de iteraciones, tokens y tiempo; reintentos controlados
- Decisión agente único vs nodos especializados confirmada con el profesor
- Diagrama del grafo en docs/architecture

**Subtareas**

- [ ] Confirmar con el profesor agente único vs nodos especializados — Amado
- [ ] Modelar espacio de estados y nodos del grafo — Iván
- [ ] Límites de iteraciones, tokens, timeouts y reintentos — Iván
- [ ] Migrar herramientas al grafo y pruebas con proveedor fake — Iván

### H27 · Comparación DFS vs BFS en un problema de planificación  
**Responsable:** Estefanía · **Fase:** 4 · **Puntos:** 5 · **Prioridad:** Medium

_Como equipo, quiero comparar DFS y BFS sobre un problema de planificación del dominio para cumplir el entregable 4._

**Criterios de aceptación**

- Problema definido (p. ej. plan de redistribución entre ubicaciones)
- BFS y DFS implementados con métricas: nodos expandidos, tiempo y calidad de solución
- Documento comparativo en docs/ai-evaluation

**Subtareas**

- [ ] Definir el problema de planificación y su espacio de estados — Estefanía
- [ ] Implementar BFS y DFS con métricas — Estefanía
- [ ] Documento comparativo DFS/BFS — Estefanía

## E11 · Calidad, evaluación y seguridad

### H28 · Evaluación del agente con dataset versionado  
**Responsable:** Estefanía · **Fase:** 3 · **Puntos:** 5 · **Prioridad:** High

_Como equipo, quiero medir la calidad del agente con un conjunto de 30 a 50 preguntas de prueba._

**Criterios de aceptación**

- Dataset versionado con pregunta, herramienta y argumentos esperados, resultado de referencia y criterio
- Runner que calcula selección de herramienta, argumentos válidos, fundamentación y abstención
- Reporte comparativo modelo remoto vs local

**Subtareas**

- [ ] Dataset de 30-50 preguntas por categoría — Estefanía
- [ ] Runner de evaluación con métricas §13.2 — Estefanía
- [ ] Reporte comparativo remoto vs local — Estefanía

### H29 · Pruebas E2E, seguridad y observabilidad  
**Responsable:** Amado · **Fase:** 4 · **Puntos:** 5 · **Prioridad:** High

_Como equipo, quiero pruebas de extremo a extremo y de seguridad para demostrar que los flujos críticos funcionan._

**Criterios de aceptación**

- Flujo Playwright de 10 pasos de la §14.4 en verde
- Pruebas de seguridad de la §14.5 (anónimo, permisos, CSRF, inyección, secretos)
- Logs estructurados y medición p95 de API y consultas

**Subtareas**

- [ ] Configurar Playwright y flujo E2E completo — Amado
- [ ] Pruebas de seguridad de la §14.5 — Amado
- [ ] Logs estructurados y métricas de rendimiento p95 — Iván

## E12 · Despliegue y entrega final

### H30 · Despliegue del sistema (entorno pendiente de definir)  
**Responsable:** Amado · **Fase:** 4 · **Puntos:** 5 · **Prioridad:** High

_Como equipo, quiero el sistema desplegado en el entorno acordado para la demostración final._

**Criterios de aceptación**

- PENDIENTE: Amado define proveedor/entorno y lo documenta en un ADR
- Imágenes de producción: gunicorn, build estático del frontend y proxy inverso bajo un mismo dominio
- DEBUG desactivado, HTTPS, cookies Secure y secretos del entorno
- Smoke tests después del despliegue

**Subtareas**

- [ ] [PENDIENTE] Definir entorno de despliegue y registrar ADR — Amado
- [ ] Dockerfiles de producción y proxy inverso — Amado
- [ ] Configuración de producción y gestión de secretos — Amado
- [ ] Ejecutar despliegue y smoke tests — Amado

### H31 · Documentación final y demostración  
**Responsable:** Amado · **Fase:** 4 · **Puntos:** 3 · **Prioridad:** Medium

_Como equipo, quiero la documentación y la demo final listas para presentar el proyecto._

**Criterios de aceptación**

- Arquitectura final, API y base de datos documentadas
- Manual de usuario
- Guion de demo de la §20 ensayado y presentación final

**Subtareas**

- [ ] Documentación técnica y de arquitectura final — Amado
- [ ] Manual de usuario — Estefanía
- [ ] Guion de demo y presentación final — Amado
