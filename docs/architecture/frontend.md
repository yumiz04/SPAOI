# Frontend — arquitectura y guía de trabajo

React 19 + Vite 8 + TypeScript, Material UI, React Router y TanStack Query. La sesión es la
de Django (cookie `HttpOnly`) y las escrituras se protegen con `X-CSRFToken`. El detalle del
stack está en [ADR 0001](adr/0001-stack-y-arquitectura.md) y el contrato HTTP en
[`docs/api/contrato_api.md`](../api/contrato_api.md).

## Estructura

```
frontend/
├── index.html
├── vite.config.ts       # proxy /api y configuración de Vitest
├── src/
│   ├── app/             # App (rutas), providers, queryClient, theme
│   ├── components/      # compartidos: FullPageLoader, QueryStates, DataKindChip, PaginationBar, PeriodFields, chartGeometry
│   ├── features/
│   │   ├── assistant/   # chat, Markdown, historial de conversaciones
│   │   ├── auth/        # api, AuthProvider, rutas protegidas, LoginForm
│   │   ├── catalog/     # tabla de productos, filtros y detalle de producto
│   │   ├── forecasts/   # pronósticos guardados y gráfica histórico + pronóstico (SVG)
│   │   ├── inventory/   # existencias por ubicación, barras por producto, LocationSelect
│   │   ├── layout/      # AppLayout, SideMenu, UserMenu
│   │   ├── lots/        # lotes con caducidad próxima resaltada
│   │   ├── movements/   # historial de movimientos por producto y periodo
│   │   ├── purchases/   # órdenes de compra con estado
│   │   ├── risks/       # evaluaciones de riesgo, explicación y parámetros de riesgo
│   │   ├── sales/       # tendencia mensual (SVG) y ventas por producto
│   │   └── suppliers/   # proveedores e indicadores de entrega
│   ├── hooks/           # useDebouncedValue, useUrlFilters
│   ├── pages/           # páginas delgadas (login, dashboard, productos, inventario, 404, ...)
│   ├── services/        # apiClient, formatos, paginación, periodos y tipos comunes
│   └── test/            # MSW, renderApp, sesión simulada, fixtures y setup de Vitest
├── Dockerfile · .dockerignore
```

Convenciones:

- Cada dominio vive en `src/features/<feature>/`; las páginas de `src/pages/` sólo componen.
- Todo acceso HTTP pasa por `src/services/apiClient.ts` y rutas `/api/...`; no se llaman
  endpoints absolutos ni se usan claves de API en el bundle (`VITE_*` sólo para el proxy).
- Cada vista debe cubrir estados de carga, error y vacío cuando maneje datos (las vistas con
  datos llegan en H12–H14).
- Los componentes compartidos van en `src/components/`; los hooks reutilizables, en
  `src/hooks/`.

## Sesión y CSRF

- `AuthProvider` restaura la sesión con `GET /api/auth/me/` mediante TanStack Query
  (`retry: false`). Mientras carga, `isBootstrapping` muestra un loader a pantalla completa.
- `login()` hace `POST /api/auth/login/`, guarda el usuario en la caché de React Query
  (memoria) y limpia las consultas previas. `logout()` hace `POST /api/auth/logout/`, limpia
  la caché y deja la aplicación en `/login`.
- `apiClient` envía `credentials: 'include'` en todas las peticiones. En métodos de escritura
  (`POST`, `PUT`, `PATCH`, `DELETE`) lee la cookie `csrftoken` y la envía en `X-CSRFToken`.
  Si la cookie no existe, pide antes `GET /api/auth/csrf/`.
- Nunca se usa `localStorage` ni `sessionStorage`: no hay tokens ni credenciales en el
  navegador más allá de las cookies que gestiona Django.
- Los errores del envelope `{error: {code, message, details}}` se convierten en `ApiError`
  (`status`, `code`, `message`, `details`); las vistas muestran el mensaje sin trazas.

## Rutas

| Ruta | Acceso | Contenido |
|---|---|---|
| `/login` | Sólo anónimos | Formulario de inicio de sesión |
| `/dashboard` | Sesión | Página inicial: KPIs, alertas de caducidad, productos en riesgo alto y órdenes pendientes (H14) |
| `/products` | Sesión | Tabla paginada de productos con búsqueda y filtros por categoría y subcategoría (H12) |
| `/products/:productId` | Sesión | Ficha del producto y existencias por ubicación en barras (H12) |
| `/inventory` | Sesión | Existencias por ubicación, con selector de ubicación (H12) |
| `/movements` | Sesión | Movimientos de un producto en un periodo (H13) |
| `/sales` | Sesión | Tendencia mensual de unidades y ventas por producto en un periodo (H13) |
| `/purchases` | Sesión | Órdenes de compra con estado; filtro por estado y proveedor (H13) |
| `/suppliers` | Sesión | Proveedores con lead time declarado y real (H13) |
| `/lots` | Sesión | Lotes con la caducidad próxima o vencida resaltada (H13) |
| `/risks` | Sesión | Evaluaciones de riesgo con nivel, filtros y panel de explicación; administrador o encargado pueden evaluar (H25) |
| `/forecasts` | Sesión | Pronósticos de demanda y gráfica de ventas mensuales con la estimación marcada como pronóstico (H25) |
| `/assistant` | Sesión | Chat con el asistente, respuestas en Markdown e historial de conversaciones |
| `/admin` | Sesión + rol `administrador` (o superusuario) | Administración: documentos RAG (H19) y parámetros de riesgo (H25) |
| `/admin/risk-parameters` | Sesión + rol `administrador` (o superusuario) | Umbrales del riesgo de desabasto y su historial (H25) |
| `*` | Público | 404 |

- `ProtectedRoute` redirige a `/login` conservando el destino en `state.from`; tras el login
  se vuelve a esa ruta. `PublicOnlyRoute` evita que un usuario autenticado vea el login.
- `RequireRole` es una guarda de interfaz: **el backend siempre vuelve a validar permisos**.
- El menú lateral sigue las vistas de la especificación §11.1 y muestra el usuario y su rol;
  «Administración» sólo aparece para administradores.

## Vistas de datos (H12)

- **Estados:** cada sección con datos usa `LoadingState`, `ErrorState` (mensaje del envelope,
  sin trazas, con «Reintentar») y `EmptyState`. Si falla una parte (existencias del
  producto, ubicaciones), el resto de la vista se sigue mostrando.
- **Tipo de dato:** `DataKindChip` etiqueta los valores como **Histórico** (dato de
  AdventureWorks), **Cálculo** (por ejemplo, el total de unidades del producto) o
  **Pronóstico** (§11.2).
- **Filtros en la URL:** búsqueda, categoría, subcategoría, ubicación, página y tamaño viven
  en la query string (`useUrlFilters`), así que se conservan al recargar y al volver desde el
  detalle. Cualquier cambio de filtro vuelve a la página 1. La búsqueda se escribe en la URL
  en cada tecla y la petición espera 300 ms (`useDebouncedValue`).
- **Paginación en el servidor:** `PaginationBar` traduce la página 1-based de la API a
  `TablePagination` (10, 20, 50 o 100 filas; 20 por defecto). Las respuestas anteriores se
  mantienen en pantalla mientras llega la siguiente (`keepPreviousData`).
- **Existencias:** un producto sin filas en `productinventory` muestra «sin existencias
  registradas», que no equivale a stock cero; las filas con 0 unidades sí se muestran. Las
  barras son proporcionales a la ubicación con más unidades del producto.
- **Ubicaciones:** el selector se alimenta de `GET /api/locations/`; sin selección se listan
  todas las existencias con su ubicación.

## Vistas de consulta (H13)

- **Periodos:** `PeriodFields` + `services/period.ts` aplican en el navegador las mismas reglas
  que la API (ambas fechas, final ≥ inicial, máximo 366 días). Con un periodo inválido no se
  hace la petición y se explica el motivo. Los periodos por defecto son el último año del
  histórico: movimientos `2013-08-03 → 2014-08-03`, ventas `2013-07-01 → 2014-06-30`.
- **Producto:** `ProductPicker` (Autocomplete con búsqueda en `/api/products/`) guarda el
  `id` en la URL y recupera el nombre con el detalle. Movimientos exige producto y lo pide
  antes de consultar; en ventas es opcional.
- **Tendencia de ventas:** `SalesTrendChart` es SVG propio, sin librería de gráficas: una
  serie de columnas en el color primario, cuadrícula discreta, etiqueta directa sólo en el
  máximo, tooltip por mes accesible con teclado y una vista «Tabla» equivalente. Un mes sin
  ventas no tiene columna ni se pinta como cero; la tabla dice «Sin ventas registradas».
  Los importes de ventas se muestran sin símbolo de moneda porque AdventureWorks mezcla
  monedas.
- **Compras y proveedores:** el estado de la orden lleva icono y texto. Cada proveedor enlaza
  a sus órdenes (`/purchases?vendor=<id>`). El lead time declarado (Histórico) y el real
  (Cálculo) se muestran por separado.
- **Lotes:** las filas `proximo` y `caducado` llevan fondo y borde de color, un chip con
  icono y texto, y los días en negrita, así que el aviso no depende sólo del color. Un lote
  sin caducidad dice «Sin registrar»: no se infiere una fecha.

## Proxy y entornos

- En desarrollo, Vite reenvía `/api` a `VITE_API_PROXY_TARGET` (por defecto
  `http://localhost:8000`) conservando el `Host` del navegador, para que cookies y CSRF sean
  del mismo origen.
- En Compose, el servicio `frontend` construye la imagen y ejecuta el servidor de desarrollo
  en el puerto 5173, con el proxy apuntando a `http://backend:8000` y `node_modules` en un
  volumen propio del contenedor.
- En producción se servirá `dist/` detrás del mismo dominio que la API mediante proxy
  inverso. El proveedor de despliegue está pendiente (H30); no se añade configuración de
  ningún cloud.

## Pruebas

Vitest + jsdom + React Testing Library + MSW. `src/test/setup.ts` instala el polyfill de
`matchMedia` (layout de escritorio), limpia la caché de MSW y la cookie CSRF entre casos.
`renderApp` monta la aplicación con un `QueryClient` nuevo en cada prueba.

Casos cubiertos (H07):

- visitante anónimo en ruta protegida → `/login`;
- login correcto → dashboard con el usuario actual;
- credenciales inválidas → mensaje del backend;
- login → vuelve a la ruta pedida;
- validación local de campos vacíos;
- logout llama al endpoint y vuelve al login;
- menú lateral y usuario actual; «Administración» visible sólo para administradores;
- `/admin` denegado a un analista y permitido a un administrador;
- `apiClient`: `X-CSRFToken` desde cookie o endpoint, lecturas sin CSRF, envelope de error y
  respuestas `204`.

Casos cubiertos (H16):

- estado vacío del chat y aviso cuando el historial persistente aún no existe;
- envío de mensaje con `POST /api/agent/chat/`, conversación reutilizada en el segundo envío;
- Markdown con tablas escapando HTML, chips de herramientas y lista de fuentes;
- indicador de carga mientras el agente responde y composer deshabilitado;
- error `agent_unavailable` con el texto conservado para reintentar;
- historial desde `/api/agent/conversations/`, carga del detalle y error con reintento;
- «Nueva» limpia el hilo activo.

Casos cubiertos (H12):

- tabla de productos con enlaces al detalle, categoría, estado de catálogo y etiqueta
  «Histórico»;
- estados de carga, vacío y error con reintento en productos, detalle e inventario;
- búsqueda con debounce que vuelve a la página 1; filtros de categoría y subcategoría
  dependientes; paginación en el servidor;
- detalle con barras proporcionales, total marcado como «Cálculo», producto inexistente
  (404), identificador no numérico y «sin existencias registradas»;
- volver a la tabla conservando búsqueda y categoría;
- inventario de todas las ubicaciones (incluidas las filas con 0), filtro por ubicación desde
  el selector o la URL, ubicación sin existencias y fallo del listado de ubicaciones.

Casos cubiertos (H13):

- movimientos: pide producto antes de consultar, lee producto y periodo de la URL, usa el
  periodo por defecto, valida el periodo sin llamar a la API, elige producto con el buscador,
  y muestra vacío y error;
- ventas: columnas sólo para meses con ventas, etiqueta del máximo, vista de tabla
  equivalente, tabla por producto sin conversión de moneda, periodo por defecto, filtro por
  producto, periodo inválido, y vacío y error por sección;
- compras: estados, filtros «abiertas» y estado concreto, proveedor desde la URL, y vacío y
  error;
- proveedores: lead time declarado y real por separado, enlace a sus compras, búsqueda,
  vigencia, y vacío y error;
- lotes: resaltado de próximos y caducados, sin caducidad ni producto inventados, filtros
  de estado y ubicación, y diferencia entre «sin lotes» y «sin resultados».

## Comandos

```bash
cd frontend
npm ci                    # instala versiones fijadas por package-lock.json
npm run dev               # Vite en http://localhost:5173
npm run lint              # oxlint
npm run typecheck         # tsc -b
npm test                  # Vitest (una pasada)
npm run build             # tsc -b && vite build
```

Con Docker Compose:

```bash
docker compose up -d --build backend frontend
docker compose ps
docker compose logs -f frontend
```

| Variable | Uso | Por defecto |
|---|---|---|
| `FRONTEND_PORT` | Puerto publicado del frontend | `5173` |
| `VITE_API_PROXY_TARGET` | Destino del proxy `/api` | `http://localhost:8000` en local; `http://backend:8000` en Compose |

Sólo se exponen al bundle las variables `VITE_*`; nunca se guardan secretos en ellas.

## Alcance de H07

Incluye el proyecto React + Vite + TS, el cliente HTTP con sesión y CSRF, login, rutas
protegidas, layout principal, pruebas del flujo y el servicio de Compose. **No incluye** datos
operativos de dashboard/inventario (H12–H14), gestión de usuarios, permisos de dominio ni
despliegue (H30).

## Alcance de H16

Incluye la vista `/assistant`: lista de mensajes, composer con Enter/Mayús+Enter, indicador de
carga, respuestas en Markdown (tablas GFM) con herramientas y fuentes, y panel de historial
contra `/api/agent/conversations/`. Las conversaciones enviadas en la sesión se conservan en
memoria para poder seguir el hilo aunque la persistencia todavía no exista.

El detalle de una conversación se solicita a `/api/agent/conversations/{id}/`; ambos recursos
pertenecen a la persistencia de H18. Mientras no estén disponibles, el panel muestra un aviso
y no bloquea el chat. **No incluye** la ejecución real de herramientas (H17), la persistencia
y auditoría del backend (H18), RAG (H19–H20) ni el motor de reglas y Bayes (H21–H22).
Desde H18 ambos recursos existen, así que el panel muestra el historial guardado.

## Alcance de H19

`/admin` deja de ser un aviso y enlaza a `/admin/documents` (sólo rol `administrador`):

- `features/documents/DocumentUploadForm.tsx`: selecciona un `.txt`, `.md` o `.pdf` (el
  formato se revisa antes de enviar; el tamaño lo valida el backend), nombre opcional y
  resultado de la indexación con los primeros fragmentos, o un aviso si se guardó sin indexar.
- `features/documents/DocumentList.tsx`: versiones con estado, vigencia, fragmentos,
  proveedor, carga e indexación; filtros por estado y «solo vigentes» en la URL; botón
  Reindexar por fila con su resultado o el error `503`.
- `services/apiClient.ts` acepta `FormData`: no fija `Content-Type` para que el navegador
  envíe `multipart/form-data` con su boundary, y mantiene cookies y `X-CSRFToken`.

## Alcance de H14

`/dashboard` consume `GET /api/dashboard/summary/` desde `features/dashboard/`:

- `DashboardSummary.tsx`: tarjetas KPI (región accesible «Indicador: …») con su valor,
  descripción, fuente (en el tooltip) y etiqueta `DataKindChip`. Un valor `null` se muestra
  como «No disponible».
- Paneles **Alertas de caducidad** (conteo por severidad y las 5 más graves; enlace a
  `/lots`), **Productos en riesgo alto** (estado vacío explícito mientras no haya evaluaciones
  de riesgo) y **Órdenes de compra pendientes** (enlace a `/purchases?status=pending`). Cada
  panel muestra su tipo de dato: Histórico, Cálculo o Pronóstico.
- Estados de carga, error con reintento y vacío.
- `src/test/handlers.ts` responde por defecto al resumen, porque `/dashboard` es la página de
  inicio tras el login en las demás pruebas.

**No incluye** la vista de riesgos (`/risks`), filtros en el dashboard ni gráficas.

## Alcance de H25

- **`/risks`** (`features/risks/RiskList.tsx`): última evaluación de cada producto y
  ubicación de `GET /api/risks/`, de mayor a menor puntaje.
  - Filtros por nivel, producto y ubicación en la URL.
  - Cada nivel se muestra con texto, icono y color (`RiskLevelChip`), y la tabla está
    etiquetada como Cálculo.
  - «Ver explicación» abre un panel lateral (`RiskExplanation.tsx`) con: puntaje y nivel,
    texto de la explicación, fecha de corte, variables (cobertura, tiempo de entrega y su
    fuente, CV) con sus grados de pertenencia, reglas activadas con su porcentaje (marcando
    las de la §8.4), datos faltantes y notas.
  - Administrador o encargado ven «Evaluar riesgo ahora» (`POST /api/risks/evaluate/`) con el
    resumen por nivel.
- **`/forecasts`** (`features/forecasts/`): pronósticos de `GET /api/forecasts/`, con filtros
  por producto y método, y el WAPE del método frente al ingenuo.
  - La página advierte que son estimaciones exploratorias.
  - `ForecastChart.tsx` dibuja en SVG las ventas mensuales (Histórico) y una columna con
    textura y borde discontinuo para la demanda estimada del horizonte (Pronóstico). Incluye
    leyenda, etiqueta «≈», marca de los meses usados, tooltips por columna y vista de tabla.
  - El detalle muestra MAE, RMSE y WAPE en los meses reservados, un aviso si el ingenuo fue
    mejor y las notas del cálculo.
- **`/admin/risk-parameters`** (`features/risks/RiskThresholdsAdmin.tsx`, solo
  administrador): formulario de cobertura crítica, cobertura baja y variabilidad alta con
  las mismas validaciones que la API (`PUT /api/risks/config/`).
  - Muestra si rigen los valores predeterminados, permite volver a ellos y lista el historial
    de configuraciones.
  - Aclara que los cambios se aplican en la próxima evaluación.
- `components/chartGeometry.ts` reúne la escala y la forma de columna que ya usaba la
  tendencia de ventas, ahora compartidas con la gráfica de pronóstico.

Pruebas en `features/risks/RiskList.test.tsx`, `features/risks/RiskThresholdsAdmin.test.tsx`
y `features/forecasts/ForecastView.test.tsx`.

**No incluye** la generación de pronósticos desde la interfaz, la edición de reglas difusas
ni la administración de usuarios.
