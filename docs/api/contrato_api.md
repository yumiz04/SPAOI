# Contrato de la API

Documento vivo del contrato REST de SPAOI. Se actualiza en el mismo PR que cambia el
comportamiento. La referencia interactiva se genera desde el código en `/api/docs/`
(drf-spectacular) y el esquema OpenAPI en `/api/schema/`.

Prefijo común: `/api/`. Nombres de recursos en inglés y plural.

## Convenciones

- **Autenticación:** sesión de Django por cookie (`sessionid`, `HttpOnly`) y protección CSRF.
  El cliente envía el token en la cabecera `X-CSRFToken` en toda operación de escritura.
  Nunca se guardan tokens ni credenciales en `localStorage`.
- **Fechas:** ISO 8601 con zona horaria. La zona por defecto es `UTC` (`DJANGO_TIME_ZONE`).
- **Dinero:** cadena decimal, no número flotante.
- **Listas paginadas:** `{count, next, previous, results}`. Parámetros `page` y `page_size`
  (por defecto 20, máximo 100). Una página no válida responde `400`.

### Formato de error

Todas las respuestas de error usan el mismo envelope:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Datos inválidos.",
    "details": {"username": ["Este campo es obligatorio."]}
  }
}
```

| `code` | HTTP | Cuándo |
|---|---|---|
| `validation_error` | 400 | Campos inválidos, falta un dato obligatorio o página no válida |
| `invalid_credentials` | 400 | Usuario o contraseña incorrectos, o cuenta inactiva |
| `not_authenticated` | 403 | La operación exige sesión y no hay usuario autenticado |
| `authentication_failed` | 403 | La sesión no se pudo validar |
| `csrf_failed` | 403 | Falta el token CSRF o no es válido |
| `permission_denied` | 403 | El usuario autenticado no tiene el rol/permiso requerido |
| `not_found` | 404 | El recurso no existe |
| `method_not_allowed` | 405 | Método HTTP no soportado por el endpoint |
| `throttled` | 429 | Límite de solicitudes excedido |
| `agent_unavailable` | 503 | El proveedor LLM no está configurado o no pudo responder |

`details` conserva el detalle de DRF (errores por campo, texto de la excepción) para que el
frontend señale el campo concreto sin interpretar mensajes. Los fallos no controlados
responden `500` sin traza.

## Autenticación

### `GET /api/auth/csrf/`

Público. Devuelve el token CSRF y deja la cookie `csrftoken` (legible por JavaScript:
`CSRF_COOKIE_HTTPONLY=False`, porque el frontend debe enviarla en `X-CSRFToken`).

```json
{"csrfToken": "..."}
```

Es el primer paso del flujo: el cliente llama a este endpoint al cargar la aplicación.

### `POST /api/auth/login/`

Público, exige token CSRF. Cuerpo:

```json
{"username": "usuario", "password": "contraseña"}
```

Respuesta `200`:

```json
{
  "user": {
    "id": 1,
    "username": "usuario",
    "email": "usuario@example.com",
    "first_name": "",
    "last_name": "",
    "full_name": "",
    "roles": ["analista"],
    "is_staff": false,
    "is_superuser": false
  },
  "csrfToken": "..."
}
```

Al iniciar sesión Django rota el token CSRF y actualiza la cookie `csrftoken`. El cuerpo
incluye `csrfToken` como alternativa para clientes que no leen cookies, pero la SPA vuelve a
leer la cookie tras el login porque es la que Django rota. La cookie `sessionid` es `HttpOnly`
y `SameSite=Lax` (en producción también `Secure`).

Errores: `400 validation_error` si faltan campos; `400 invalid_credentials` si las
credenciales son incorrectas o la cuenta está inactiva; `403 csrf_failed` sin token.

### `POST /api/auth/logout/`

Exige sesión y token CSRF. Sin cuerpo. Respuesta `204` y descarta la sesión. Después,
`GET /api/auth/me/` vuelve a responder `403 not_authenticated`.

### `GET /api/auth/me/`

Exige sesión. Devuelve el usuario actual con el mismo formato que `user` en el login:

```json
{
  "id": 1,
  "username": "usuario",
  "email": "usuario@example.com",
  "first_name": "Nombre",
  "last_name": "Apellido",
  "full_name": "Nombre Apellido",
  "roles": ["encargado"],
  "is_staff": false,
  "is_superuser": false
}
```

Anónimo → `403 not_authenticated`.

## Roles

Los roles son grupos de Django y se crean con `python manage.py setup_roles` (idempotente;
el entrypoint del contenedor lo ejecuta en cada arranque). Los permisos se amplían en las
historias que crean cada dominio.

| Rol | Propósito | Permisos de cuentas |
|---|---|---|
| `administrador` | Gestión del sistema y usuarios | crear, ver, editar y borrar usuarios |
| `encargado` | Operación de inventario | ver usuarios |
| `analista` | Consulta y análisis de datos | ninguno sobre cuentas |

Las vistas que necesiten restringir por rol usan `apps.accounts.permissions.HasRole` y
declaran `allowed_roles`; si no lo declaran, el permiso deniega.

## Flujo de cookies en el frontend

1. `GET /api/auth/me/` al cargar la SPA: si hay sesión, devuelve el usuario; si no, `403`.
2. Antes de la primera escritura, si no existe la cookie `csrftoken`, la SPA llama a
   `GET /api/auth/csrf/`.
3. `POST /api/auth/login/` con `X-CSRFToken` → crea la cookie de sesión y rota `csrftoken`.
4. Toda escritura posterior envía `X-CSRFToken` con el valor actual de la cookie.
5. `POST /api/auth/logout/` con `X-CSRFToken` → `204`; la SPA limpia la caché y vuelve a
   `/login`.

`src/services/apiClient.ts` es el único punto de acceso HTTP: `credentials: 'include'`, lectura
de `csrftoken` en cada escritura y conversión del envelope de error en `ApiError`. Ni tokens ni
credenciales se guardan en `localStorage` o `sessionStorage`.

En desarrollo, Vite hace proxy de `/api/...` hacia Django para que las cookies sean del mismo
origen. En producción, frontend y API se sirven bajo el mismo dominio mediante proxy inverso.

## Endpoints de dominio

### `GET /api/products/`

Lista paginada del catálogo histórico de AdventureWorks (`production.product`). Exige
sesión. Devuelve los 504 productos, incluidos los que ya salieron de catálogo: cada fila
lo indica con `is_discontinued` y `sell_end_date`, no se ocultan datos.

Parámetros de consulta:

| Parámetro | Tipo | Descripción |
|---|---|---|
| `search` | string, máx. 100 | Busca en `name` y `product_number` sin distinguir mayúsculas. |
| `category_id` | entero ≥ 1 | Filtra por categoría comercial (`production.productcategory`). |
| `subcategory_id` | entero ≥ 1 | Filtra por subcategoría; si se envía junto con `category_id`, ambos filtros se aplican. |
| `page` | entero ≥ 1 | Página solicitada. Una página inválida responde `400`. |
| `page_size` | entero 1–100 | Tamaño de página; por defecto 20 y nunca superior a 100. |

```json
{
  "count": 504,
  "next": "http://localhost:8000/api/products/?page=2",
  "previous": null,
  "results": [
    {
      "id": 776,
      "product_number": "BK-M82B-42",
      "name": "Mountain-100 Black, 42",
      "color": "Black",
      "size": "42",
      "list_price": "3374.9900",
      "category": {"id": 1, "name": "Bikes"},
      "subcategory": {"id": 1, "name": "Mountain Bikes"},
      "is_discontinued": true,
      "sell_end_date": "2012-05-29T00:00:00Z"
    }
  ]
}
```

`category` y `subcategory` son `null` cuando el producto no tiene clasificación (por
ejemplo, el producto 1 «Adjustable Race»). `list_price` es cadena decimal.

Errores: `400 validation_error` si `page`, `page_size`, `category_id` o `subcategory_id`
no son válidos; `403 not_authenticated` sin sesión. Un `category_id` inexistente devuelve
una lista vacía, no un `404`.

### `GET /api/products/{id}/`

Detalle de un producto con su categoría, su subcategoría y las unidades de talla y peso.
Exige sesión. Los campos de lista se amplían con:

| Campo | Descripción |
|---|---|
| `make_flag` · `finished_goods_flag` | Indicadores de fabricación y producto terminado. |
| `standard_cost` | Costo estándar como cadena decimal. |
| `safety_stock_level` · `reorder_point` | Umbrales definidos en AdventureWorks. |
| `weight` | Peso como cadena decimal; `weight_unit_measure` da su unidad. |
| `size_unit_measure` · `weight_unit_measure` | `{code, name}` o `null`; el código pierde el relleno de `character(3)`. |
| `days_to_manufacture` | Días de fabricación. |
| `product_line` · `product_class` · `style` | Códigos de clasificación sin espacios sobrantes. |
| `sell_start_date` · `sell_end_date` · `discontinued_date` | Vigencia comercial; no se infiere ninguna fecha. |
| `modified_date` | Última modificación en AdventureWorks. |

```json
{
  "id": 776,
  "product_number": "BK-M82B-42",
  "name": "Mountain-100 Black, 42",
  "color": "Black",
  "size": "42",
  "list_price": "3374.9900",
  "category": {"id": 1, "name": "Bikes"},
  "subcategory": {
    "id": 1,
    "name": "Mountain Bikes",
    "category": {"id": 1, "name": "Bikes"}
  },
  "is_discontinued": true,
  "sell_end_date": "2012-05-29T00:00:00Z",
  "make_flag": true,
  "finished_goods_flag": true,
  "standard_cost": "1898.0944",
  "safety_stock_level": 100,
  "reorder_point": 75,
  "weight": "20.77",
  "size_unit_measure": {"code": "CM", "name": "Centimeter"},
  "weight_unit_measure": {"code": "LB", "name": "US pound"},
  "days_to_manufacture": 4,
  "product_line": "M",
  "product_class": "H",
  "style": "U",
  "sell_start_date": "2011-05-31T00:00:00Z",
  "discontinued_date": null,
  "modified_date": "2014-02-08T10:01:36.827000Z"
}
```

AdventureWorks no guarda una unidad de venta por producto, solo la unidad de la talla y la
del peso; el contrato no inventa ninguna otra. La consulta de referencia es
`database/scripts/referencia/12_catalogo_productos.sql` y las pruebas comparan el detalle
con su resultado.

Errores: `403 not_authenticated` sin sesión; `404 not_found` si el producto no existe.

### `GET /api/categories/`

Categorías comerciales con sus subcategorías, ordenadas por nombre. Exige sesión; usa el
mismo envelope paginado que las listas (`page`, `page_size`). El filtro `category_id` de
`/api/products/` consume estos identificadores.

```json
{
  "count": 4,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "name": "Bikes",
      "subcategories": [
        {"id": 1, "name": "Mountain Bikes"},
        {"id": 2, "name": "Road Bikes"},
        {"id": 3, "name": "Touring Bikes"}
      ]
    }
  ]
}
```

Errores: `403 not_authenticated` sin sesión.

### `GET /api/inventory/`

Existencias actuales por producto y ubicación, leídas de `production.productinventory`.
Exige sesión. Es una **foto sin fecha de corte ni histórico**: la única fecha es
`modified_date` de la fila de origen.

Parámetros de consulta (todos opcionales):

| Parámetro | Tipo | Descripción |
|---|---|---|
| `product_id` | entero ≥ 1 | Limita a un producto. |
| `location_id` | entero ≥ 1 | Limita a una ubicación. |
| `page` · `page_size` | entero | Paginación estándar: 20 por defecto, máximo 100. |

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "product": {"id": 776, "product_number": "BK-M82B-42", "name": "Mountain-100 Black, 42"},
      "location": {"id": 7, "name": "Finished Goods Storage"},
      "quantity": 78,
      "shelf": "N/A",
      "bin": 0,
      "modified_date": "2011-05-01T00:00:00Z"
    },
    {
      "product": {"id": 776, "product_number": "BK-M82B-42", "name": "Mountain-100 Black, 42"},
      "location": {"id": 60, "name": "Final Assembly"},
      "quantity": 116,
      "shelf": "N/A",
      "bin": 0,
      "modified_date": "2011-05-01T00:00:00Z"
    }
  ]
}
```

- Se **incluyen las filas con `quantity` 0** porque son un dato real de la foto. Un producto
  sin fila en `productinventory` no aparece: es «sin existencias registradas», no «stock
  cero». Un `product_id` o `location_id` inexistente devuelve una lista vacía, no un `404`.
- Orden estable por `product_id` y `location_id`.
- Errores: `400 validation_error` si `product_id`, `location_id`, `page` o `page_size` no son
  válidos; `403 not_authenticated` sin sesión.

### `GET /api/locations/`

Ubicaciones de inventario de `production.location`, ordenadas por nombre. Exige sesión;
usa el envelope paginado estándar (`page`, `page_size`). Son 14 ubicaciones, así que
`page_size=100` las trae todas. Alimenta el filtro `location_id` de `/api/inventory/` en la
vista web de inventario (H12).

```json
{
  "count": 14,
  "next": null,
  "previous": null,
  "results": [
    {"id": 30, "name": "Debur and Polish"},
    {"id": 60, "name": "Final Assembly"},
    {"id": 7, "name": "Finished Goods Storage"}
  ]
}
```

Errores: `400 validation_error` si `page` o `page_size` no son válidos; `403
not_authenticated` sin sesión.

### `GET /api/movements/`

Movimientos de inventario de un producto en un periodo. Exige sesión. Lee
`production.transactionhistory`, que registra el efecto de ventas (`S`), compras (`P`) y
órdenes de trabajo (`W`).

| Parámetro | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `product_id` | entero ≥ 1 | Sí | Producto consultado. |
| `date_from` | fecha ISO (`YYYY-MM-DD`) | Sí | Primer día del periodo, inclusive. |
| `date_to` | fecha ISO (`YYYY-MM-DD`) | Sí | Último día del periodo, inclusive. |
| `page` · `page_size` | entero | No | Paginación estándar: 20 por defecto, máximo 100. |

El periodo (`date_from` → `date_to`, ambos inclusive) no puede abarcar más de **366 días
naturales**; un rango mayor responde `400`. `date_to` no puede ser anterior a `date_from`.

```json
{
  "count": 13,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 212385,
      "product": {"id": 870, "product_number": "WB-H098", "name": "Water Bottle - 30 oz."},
      "date": "2014-06-30T00:00:00Z",
      "transaction_type": "S",
      "transaction_type_label": "Salida por venta",
      "direction": "salida",
      "quantity": 1,
      "reference_order_id": 75104,
      "reference_order_line_id": 1,
      "unit_cost": "4.9900"
    }
  ]
}
```

- `quantity` siempre es positiva: la dirección del efecto se deduce del tipo.
  `direction` es `salida` para `S` y `entrada` para `P`/`W`;
  `transaction_type_label` es la etiqueta legible del tipo.
- La tabla de origen **no registra ubicación ni saldo acumulado**; por eso la respuesta no
  incluye ninguna de las dos cosas y tampoco se infiere un saldo.
- `unit_cost` es el costo real de la transacción como cadena decimal. `reference_order_id`
  y `reference_order_line_id` identifican el pedido o la orden de trabajo de origen.
- Orden descendente por fecha y, dentro del mismo día, por identificador.
- El dump histórico abarca **2013-07-31 → 2014-08-03**; un periodo fuera de ese rango
  devuelve una lista vacía. La consulta de referencia es
  `database/scripts/referencia/04_movimientos_producto.sql`.
- Errores: `400 validation_error` (falta `product_id`/`date_from`/`date_to`, fecha inválida,
  periodo invertido o mayor de 366 días, página inválida); `403 not_authenticated` sin
  sesión.

### `GET /api/sales/`

Ventas históricas agregadas por producto en un periodo. Exige sesión. Lee
`sales.salesorderdetail` y `sales.salesorderheader`.

| Parámetro | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `date_from` | fecha ISO (`YYYY-MM-DD`) | Sí | Primer día del periodo, inclusive. |
| `date_to` | fecha ISO (`YYYY-MM-DD`) | Sí | Último día del periodo, inclusive. |
| `product_id` | entero ≥ 1 | No | Limita a un producto. |
| `page` · `page_size` | entero | No | Paginación estándar: 20 por defecto, máximo 100. |

El periodo no puede abarcar más de **366 días naturales** y `date_to` no puede ser
anterior a `date_from`.

```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "product": {"id": 870, "product_number": "WB-H098", "name": "Water Bottle - 30 oz."},
      "units_sold": 9,
      "orders": 9,
      "line_amount": "44.91"
    }
  ]
}
```

- Una fila por producto con líneas en el periodo; `orders` cuenta pedidos distintos.
- `line_amount` es `orderqty * unitprice * (1 - unitpricediscount)` sumado, calculado
  porque el port no incluye la columna `linetotal`. Los importes están **en la moneda de
  cada pedido**: AdventureWorks mezcla monedas y la API no las convierte, por eso el orden
  es por `units_sold` descendente y no por importe.
- Un producto sin ventas en el periodo no aparece; un `product_id` inexistente devuelve
  una lista vacía, no un `404`.
- El conjunto histórico abarca **2011-05-31 → 2014-06-30**; el último trimestre completo
  es **2014-04-01 → 2014-06-30**. La consulta de referencia es
  `database/scripts/referencia/05_top_vendidos_trimestre.sql`.
- Errores: `400 validation_error` (falta una fecha, fecha inválida, periodo invertido o
  mayor de 366 días, `product_id` o página inválidos); `403 not_authenticated` sin sesión.

### `GET /api/sales/trend/`

Tendencia mensual de ventas en un periodo, para la gráfica de la vista web (H13). Exige
sesión. Usa los **mismos parámetros y validaciones** que `GET /api/sales/` (`date_from` y
`date_to` obligatorios e inclusivos, como máximo 366 días; `product_id` opcional).

```json
{
  "date_from": "2014-04-01",
  "date_to": "2014-06-30",
  "product_id": null,
  "results": [
    {"month": "2014-04", "units_sold": 5313, "orders": 2115},
    {"month": "2014-05", "units_sold": 15884, "orders": 2411},
    {"month": "2014-06", "units_sold": 2130, "orders": 939}
  ]
}
```

- Una fila por mes (`YYYY-MM`, truncado en UTC) **con líneas de venta**; los meses sin
  ventas no aparecen y no se rellenan con ceros. Orden ascendente por mes.
- `units_sold` suma `orderqty`; `orders` cuenta pedidos distintos del mes. **No se suman
  importes** porque AdventureWorks mezcla monedas.
- No se pagina: con un periodo de 366 días como máximo, son 13 meses como mucho.
- Errores: los mismos que `GET /api/sales/` (`400 validation_error`, `403
  not_authenticated`).

### `GET /api/purchase-orders/`

Órdenes de compra históricas con su estado, total y unidades agregadas. Exige sesión.
Lee `purchasing.purchaseorderheader` y `purchasing.purchaseorderdetail`.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `pending` | booleano | `true` devuelve los estados 1 (pendiente) y 2 (aprobada); `false`, los estados 3 (rechazada) y 4 (completa). |
| `status` | entero 1–4 | Filtra un código de estado concreto; se puede combinar con `pending`. |
| `vendor_id` | entero ≥ 1 | Limita a un proveedor. |
| `date_from` · `date_to` | fecha ISO | Rango de fecha de la orden; se envían **juntos** y no superan 366 días. |
| `page` · `page_size` | entero | Paginación estándar: 20 por defecto, máximo 100. |

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 4009,
      "order_date": "2013-11-09T00:00:00Z",
      "ship_date": "2013-12-04T00:00:00Z",
      "vendor": {"id": 1546, "name": "Green Lake Bike Company"},
      "status": 2,
      "status_label": "Aprobada",
      "total": "16406.50",
      "units_ordered": 1500,
      "units_received": 1500
    }
  ]
}
```

- `status_label` es la etiqueta legible del código (no existe texto de estado en el
  origen). `total` se reconstruye como `subtotal + taxamt + freight` porque el port no
  tiene la columna calculada `totaldue`.
- `units_ordered` y `units_received` suman las líneas; una orden sin líneas devuelve 0.
  `receivedqty` no tiene fracciones en el dump, así que se expone como entero.
- Orden descendente por `order_date` y, dentro del mismo día, por identificador.
- Errores: `400 validation_error` (`status` fuera de 1–4, `vendor_id` o página inválidos,
  sólo una de las dos fechas, periodo invertido o mayor de 366 días);
  `403 not_authenticated` sin sesión. La consulta de referencia es
  `database/scripts/referencia/06_ordenes_compra_pendientes.sql`.

### `GET /api/suppliers/`

Proveedores con su tiempo de entrega declarado e histórico. Exige sesión. Lee
`purchasing.vendor`, `purchasing.productvendor` y `purchasing.purchaseorderheader`.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `active` | booleano | Filtra por `purchasing.vendor.activeflag`. |
| `search` | string, máx. 100 | Busca en el nombre sin distinguir mayúsculas. |
| `page` · `page_size` | entero | Paginación estándar: 20 por defecto, máximo 100. |

```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1546,
      "name": "Green Lake Bike Company",
      "account_number": "GREENLA0001",
      "credit_rating": 1,
      "preferred": true,
      "active": true,
      "product_count": 3,
      "average_lead_time_days": "45.0",
      "min_lead_time_days": 45,
      "max_lead_time_days": 45,
      "historical_average_lead_time_days": "25.0"
    }
  ]
}
```

- **Dos métricas distintas, etiquetadas por separado.** `average_lead_time_days`,
  `min_lead_time_days` y `max_lead_time_days` son el **lead time declarado** por par
  producto–proveedor (`productvendor.averageleadtime`), agregado por proveedor.
  `historical_average_lead_time_days` es el promedio real de `shipdate - orderdate` de sus
  órdenes de compra (en días, un decimal).
- El histórico no sirve para ordenar proveedores: 4 000 de 4 012 órdenes tienen una
  diferencia de 9 días y sólo 12 de 25, por eso el contrato expone el valor declarado como
  principal. No se inventa un lead time único por proveedor.
- Un proveedor sin enlaces de producto devuelve `product_count: 0` y `null` en las métricas
  declaradas; uno sin órdenes devuelve `null` en el histórico. No se ocultan proveedores
  inactivos ni sin datos.
- Orden alfabético por nombre. La consulta de referencia es
  `database/scripts/referencia/07_proveedores_tiempo_entrega.sql`.
- Errores: `400 validation_error` (`active` o `search` inválidos, página inválida);
  `403 not_authenticated` sin sesión.

### `GET /api/lots/`

Lista paginada de lotes registrados por el sistema (`app.app_lote`). Exige sesión. La
lectura está disponible para cualquier usuario autenticado; **la escritura exige el rol
`administrador`**.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `product_id` | entero ≥ 1 | Limita a un producto. |
| `location_id` | entero ≥ 1 | Limita a una ubicación. |
| `expiry_status` | `sin_caducidad` · `caducado` · `proximo` · `vigente` | Estado calculado con el umbral `EXPIRY_ALERT_DAYS`. |
| `page` · `page_size` | entero | Paginación estándar: 20 por defecto, máximo 100. |

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 12,
      "lot_code": "DEMO-776-07-A",
      "product": {"id": 776, "product_number": "BK-M82B-42", "name": "Mountain-100 Black, 42"},
      "location": {"id": 7, "name": "Finished Goods Storage"},
      "received_at": "2026-10-28T00:00:00Z",
      "expires_at": "2026-12-12T00:00:00Z",
      "quantity": 12,
      "days_to_expiry": 5,
      "expiry_status": "proximo",
      "created_at": "2026-11-30T10:00:00Z",
      "updated_at": "2026-11-30T10:00:00Z"
    }
  ]
}
```

- `quantity` es la **cantidad restante** del lote, no la inicial. `expires_at` es opcional:
  AdventureWorks no tiene caducidades y el sistema **no infiere** una fecha que no se haya
  registrado. En ese caso `expires_at` y `days_to_expiry` son `null` y `expiry_status` es
  `sin_caducidad`.
- `days_to_expiry` cuenta días naturales en la zona horaria activa: `0` es «caduca hoy» y un
  valor negativo, «ya caducó». `expiry_status` se calcula con el umbral configurable
  `EXPIRY_ALERT_DAYS` (por defecto 30):

  | Valor | Significado |
  |---|---|
  | `sin_caducidad` | No hay fecha registrada; no se infiere. |
  | `caducado` | `days_to_expiry < 0`. |
  | `proximo` | `0 ≤ days_to_expiry ≤ EXPIRY_ALERT_DAYS`. |
  | `vigente` | `days_to_expiry > EXPIRY_ALERT_DAYS`. |

- `product` y `location` son referencias lógicas a AdventureWorks (no hay clave foránea). Si
  el identificador no existe en el catálogo, el objeto correspondiente es `null`; no se
  inventan nombres.
- Orden ascendente por caducidad (los más urgentes primero); los lotes sin fecha quedan al
  final y el identificador cierra el orden para que la paginación sea estable.
- Errores: `400 validation_error` si `product_id`, `location_id`, `expiry_status`, `page` o
  `page_size` no son válidos; `403 not_authenticated` sin sesión.

### `POST /api/lots/`

Exige sesión, rol `administrador` y token CSRF. Registra un lote.

```json
{
  "product_id": 776,
  "location_id": 7,
  "lot_code": "L-2026-001",
  "received_at": "2026-11-01T00:00:00Z",
  "expires_at": "2026-12-01T00:00:00Z",
  "quantity": 24
}
```

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `product_id` · `location_id` | entero ≥ 1 | Sí | Deben existir en AdventureWorks. |
| `lot_code` | string, máx. 50 | Sí | Único por producto y ubicación; se recorta. |
| `received_at` | ISO 8601 | No | Fecha de ingreso; por defecto, el momento del alta. |
| `expires_at` | ISO 8601 o `null` | No | Caducidad registrada; no se infiere. |
| `quantity` | entero ≥ 0 | Sí | Cantidad restante. |

Respuesta `201` con el mismo objeto de la lista. Errores: `400 validation_error` si falta un
campo obligatorio, el producto o la ubicación no existen, el código se repite para ese
producto y ubicación, la caducidad es anterior al ingreso o la cantidad es negativa;
`403 not_authenticated` sin sesión; `403 permission_denied` si el usuario no es
administrador; `403 csrf_failed` sin token CSRF.

### `GET /api/lots/{id}/`

Detalle de un lote. Exige sesión. Mismo formato que los elementos de la lista. Errores:
`403 not_authenticated` sin sesión; `404 not_found` si el lote no existe.

### `PUT /api/lots/{id}/` · `PATCH /api/lots/{id}/`

Reemplazo o edición parcial de un lote. Exigen sesión, rol `administrador` y token CSRF.
Validan los mismos campos que el alta; en `PATCH`, los campos omitidos conservan su valor y
`"expires_at": null` borra la caducidad registrada. Responden `200` con el lote actualizado.
Errores equivalentes a `POST /api/lots/` más `404 not_found`.

### `DELETE /api/lots/{id}/`

Borra un lote. Exige sesión, rol `administrador` y token CSRF. Respuesta `204`. Errores:
`403 not_authenticated`, `403 permission_denied`, `403 csrf_failed` o `404 not_found`.

### `POST /api/agent/chat/`

Exige sesión y token CSRF. Envía un mensaje al agente conversacional y devuelve su
respuesta junto con los datos y las fuentes disponibles.

Solicitud:

```json
{
  "conversation_id": null,
  "message": "¿Qué productos tienen riesgo alto de desabasto?"
}
```

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `conversation_id` | UUID o `null` | No | Conversación del usuario a la que se agrega el mensaje. Si se omite se crea una nueva y se devuelve su id. |
| `message` | string, 1–4000 caracteres | Sí | Mensaje del usuario; no puede estar vacío. |

Respuesta `200`:

```json
{
  "conversation_id": "8d5b7c1e-4f2a-4b7e-9a2c-0d1e2f3a4b5c",
  "answer": "Respuesta del modelo en Markdown.",
  "data": {"items": []},
  "tools_used": [],
  "sources": [],
  "created_at": "2026-12-07T10:00:00Z"
}
```

- El proveedor se elige con `LLM_PROVIDER` (`gemini`, `ollama`, `openrouter` o `fake`).
  `fake` es determinista y no consume cuota; las pruebas automáticas siempre lo usan.
- **Herramientas (H17).** El agente consulta datos sólo con herramientas de lectura que
  llaman a los selectores de dominio (nunca SQL): `buscar_productos`, `consultar_existencias`,
  `consultar_movimientos`, `consultar_ventas`, `consultar_ordenes_compra`,
  `consultar_proveedores`, `consultar_lotes`, desde H20 `buscar_politicas_inventario`,
  desde H21 `evaluar_reglas_negocio`, desde H23 `evaluar_riesgo_desabasto` (calcula el
  riesgo difuso sin guardarlo; argumentos `producto_id`, `ubicacion_id`, `nivel`,
  `fecha_referencia` y `limite`) y, desde H24, `consultar_pronostico` (calcula el pronóstico
  sin guardarlo; argumentos `producto_id`, `metodo`, `ventana_meses` 1–24, `horizonte_dias`
  1–180, `fecha_corte` y `limite`).
  Sus argumentos se validan con Pydantic (identificadores ≥ 1, `limite` 1–50 con 20 por defecto, periodos de como máximo 366 días,
  sin argumentos desconocidos).
- **Pista de intención (H22).** Antes de llamar al modelo, un clasificador Naive Bayes estima
  la intención del mensaje (existencias, ventas, compras, riesgo o documental). Si su
  probabilidad es ≥ 0.6, se añade al prompt de sistema como pista para elegir herramientas;
  nunca se responde con ella. No cambia la solicitud ni la respuesta de este endpoint (ver
  `docs/ai-evaluation/clasificador_intencion.md`).
- `data.items` contiene una entrada por llamada, en orden:

  ```json
  {
    "herramienta": "consultar_existencias",
    "ok": true,
    "data": {
      "total": 2,
      "mostrados": 2,
      "truncado": false,
      "resultados": [{"product": {"id": 776, "...": "..."}, "quantity": 78, "...": "..."}],
      "notas": ["Cantidades: dato histórico de production.productinventory ...",
                "total_unidades es un cálculo: suma de las cantidades por ubicación."],
      "total_unidades": 194
    },
    "filtros": {"producto_id": 776, "limite": 20},
    "fuente": "AdventureWorks · production.productinventory",
    "error": null
  }
  ```

  `resultados` usa el mismo formato que el endpoint REST equivalente. `notas` separa dato
  histórico de cálculo. Si faltan datos indispensables o no son válidos, `ok` es `false`,
  `data` es `null` y `error` empieza por «Faltan datos indispensables…»: el agente debe pedir
  aclaración. Si la consulta falla, `error` es un mensaje genérico, sin trazas. Una consulta
  sin resultados es `ok: true` con `total: 0`.
- **Documentos (H20).** `buscar_politicas_inventario` (`consulta` de 3–500 caracteres,
  `limite` 1–10, 4 por defecto) busca por similitud de coseno en los fragmentos de las
  versiones vigentes indexadas con el `EMBEDDING_PROVIDER` actual y descarta los que no llegan a
  `RAG_MIN_SIMILARITY`. Cada resultado trae `referencia` («politica_caducidad v1 · fragmento 2
  · p. 3»), `documento`, `version`, `fragmento`, `pagina`, `similitud`, `posible_instruccion` y
  `contenido`, y la `fuente` nombra los documentos citados («Documentos SPAOI:
  politica_caducidad v1»). Si no hay fragmentos, `data.notas` indica si no hay documentos o si
  no cubren la pregunta.
- `tools_used` lista las herramientas llamadas (sin repetir) y `sources` las fuentes de las
  llamadas correctas. Si el agente supera 12 pasos sin responder, se devuelve `503
  agent_unavailable`.
- **Registro (H18).** Cada respuesta correcta se guarda en una transacción: la conversación
  (`app_conversacion`, título = primera línea del primer mensaje, máximo 80 caracteres), el
  mensaje del usuario y el del asistente (`app_mensaje`) y un evento por llamada a
  herramienta (`app_evento_agente`) con argumentos y resultado resumidos y la duración. Una
  respuesta fallida (`503`) no se guarda. `created_at` es la fecha del mensaje guardado.
  El agente responde cada mensaje sin el contexto de los turnos anteriores; el historial es
  para consulta y auditoría.
- Errores: `400 validation_error` (mensaje vacío, demasiado largo o `conversation_id`
  inválido), `403 not_authenticated` o `csrf_failed`, `404 not_found` si `conversation_id`
  no existe o pertenece a otro usuario, y `503 agent_unavailable` si el proveedor no está
  configurado o falla. El detalle interno del fallo nunca se expone.

Se documentarán aquí al implementarse: riesgo y pronóstico (H20–H28).

### `GET /api/agent/conversations/`

Implementado en H18. Exige sesión. Devuelve **sólo** las conversaciones del usuario
autenticado, de la más reciente a la más antigua, con el envelope de lista paginada (`page`,
`page_size`). Los elementos corresponden a `app_conversacion` (`id`, `titulo`,
`created_at`).

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "8d5b7c1e-4f2a-4b7e-9a2c-0d1e2f3a4b5c",
      "title": "Riesgos de desabasto",
      "created_at": "2026-12-07T10:00:00Z"
    }
  ]
}
```

### `GET /api/agent/conversations/{id}/`

Implementado en H18; la interfaz de H16 lo usa al seleccionar una conversación. Exige
sesión y que la conversación pertenezca al usuario. Devuelve el detalle con sus mensajes en
orden cronológico (`app_mensaje`: `id`, `rol`, `contenido`, `created_at`). `role` es `user`
o `assistant`; sólo los mensajes del asistente traen `tools_used` (herramientas llamadas, sin
repetir) y `sources` (fuentes de las llamadas correctas), derivados de `app_evento_agente`.
Los resultados completos de las herramientas no se guardan, así que el detalle no incluye
`data`.

```json
{
  "id": "8d5b7c1e-4f2a-4b7e-9a2c-0d1e2f3a4b5c",
  "title": "Riesgos de desabasto",
  "created_at": "2026-12-07T10:00:00Z",
  "messages": [
    {
      "id": 1,
      "role": "user",
      "content": "¿Qué productos tienen riesgo alto?",
      "created_at": "2026-12-07T10:00:00Z"
    },
    {
      "id": 2,
      "role": "assistant",
      "content": "Se identificaron 3 productos en riesgo.",
      "created_at": "2026-12-07T10:00:05Z",
      "tools_used": ["evaluar_riesgo_desabasto"],
      "sources": []
    }
  ]
}
```

Si la conversación no existe o no pertenece al usuario: `404 not_found`.

### Documentos RAG (H19)

Exigen sesión y el rol `administrador` (`403 permission_denied` en otro caso); las escrituras
exigen además token CSRF. Una carga es una **versión** de un documento identificado por su
nombre; la versión **vigente** es la de número más alto que está indexada.

Elemento de documento:

```json
{
  "id": 2,
  "name": "politica_caducidad",
  "file_name": "politica_caducidad.md",
  "file_type": "md",
  "version": 2,
  "status": "indexado",
  "is_current": true,
  "size_bytes": 2048,
  "sha256": "9f2c…",
  "embedding_provider": "local",
  "chunk_count": 4,
  "error": "",
  "uploaded_by": "admin",
  "uploaded_at": "2026-12-08T10:00:00Z",
  "indexed_at": "2026-12-08T10:00:02Z"
}
```

`status` es `indexado`, `error` (el proveedor de embeddings falló; `error` explica el motivo y
`chunk_count` es 0) o `procesando` (transitorio). `uploaded_by` es `null` si el usuario se
eliminó.

#### `GET /api/documents/`

Lista paginada de versiones, de la más reciente a la más antigua. Parámetros: `status`
(`procesando`, `indexado`, `error`), `is_current` (`true` para sólo las vigentes), `q` (texto
del nombre), `page`, `page_size`. Nunca incluye el texto ni los vectores.

#### `POST /api/documents/`

`multipart/form-data` con:

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `file` | archivo | Sí | `.txt`, `.md` (UTF-8 o Windows-1252) o `.pdf` con texto, hasta `DOCUMENT_MAX_UPLOAD_MB` (5 MB por defecto). |
| `name` | string, máx. 150 | No | Nombre del documento; por defecto, el nombre del archivo sin extensión. Si ya existe, se crea la versión siguiente. |

Respuesta `201`: el documento con `chunks_preview` (hasta 3 fragmentos: `order`, `page` —sólo
en PDF— y `content`, recortado a 300 caracteres). El texto se divide en fragmentos de hasta
1000 caracteres que respetan párrafos, con 150 de solapamiento, y en un PDF no cruzan páginas.
Si el proveedor de embeddings falla, la versión se guarda igualmente con `status: "error"` y la
vigente anterior no cambia.

Errores `400 validation_error` con el detalle en `details.file`: formato no admitido, archivo
vacío, mayor que el límite, sin texto extraíble (por ejemplo un PDF escaneado), PDF inválido o
protegido, o texto que no está en UTF-8/Windows-1252. `415` si el cuerpo no es multipart.

#### `GET /api/documents/{id}/`

El documento con `chunks_preview`. `404 not_found` si no existe.

#### `POST /api/documents/{id}/reindex/`

Vuelve a fragmentar e indexar el texto guardado con el `EMBEDDING_PROVIDER` actual (por
ejemplo, tras cambiar de proveedor o si la carga falló) y devuelve el documento actualizado. Es
atómico: si el proveedor falla responde `503 indexing_unavailable` y el documento conserva sus
fragmentos y estado anteriores. Reindexar una versión antigua no la vuelve vigente.

### `GET /api/dashboard/summary/`

Resumen del panel principal (H14). Exige sesión (`403 not_authenticated` sin ella) y no tiene
parámetros. Cada KPI y cada panel indican su `kind`: `historico` (dato registrado en
AdventureWorks), `calculo` (agregado o evaluación del sistema) o `pronostico`.

```json
{
  "generated_at": "2026-12-08T10:00:00Z",
  "reference_date": "2026-12-08",
  "kpis": [
    {
      "key": "units_in_stock",
      "label": "Unidades en existencia",
      "value": 335974,
      "kind": "calculo",
      "description": "Suma de las existencias actuales de todas las ubicaciones.",
      "source": "AdventureWorks · production.productinventory"
    }
  ],
  "expiry_alerts": {
    "kind": "calculo",
    "total": 2,
    "by_severity": {"baja": 0, "media": 1, "alta": 0, "critica": 1},
    "results": [
      {
        "id": 12,
        "product": {"id": 870, "product_number": "WB-H098", "name": "Water Bottle - 30 oz."},
        "location": {"id": 7, "name": "Finished Goods Storage"},
        "severity": "critica",
        "message": "…",
        "created_at": "2026-12-08T09:00:00Z"
      }
    ]
  },
  "high_risk": {"kind": "calculo", "available": false, "total": null, "results": []},
  "pending_purchase_orders": {
    "kind": "historico",
    "total": 237,
    "results": [{"id": 4002, "vendor": {"id": 1574, "name": "…"}, "status": 2, "…": "…"}]
  }
}
```

KPIs (`key`), todos `calculo`:

| `key` | Valor |
|---|---|
| `units_in_stock` | Suma de `productinventory.quantity`. |
| `products_in_stock` | Productos distintos con al menos una unidad. |
| `products_below_minimum` | Productos con existencia total menor que su nivel de seguridad (regla `existencia_bajo_minimo`). |
| `high_risk_products` | Pares producto–ubicación cuya evaluación de riesgo más reciente es `alto`; `null` si no hay evaluaciones. |
| `expired_lots` | Lotes con cantidad restante y caducidad anterior a `reference_date` (regla `lote_vencido`). |
| `pending_alerts` | Alertas en estado `pendiente` de cualquier tipo. |
| `pending_purchase_orders` | Órdenes de compra en estado 1 o 2. |

Paneles (hasta 5 filas; `total` es el número completo):

- `expiry_alerts`: alertas de caducidad pendientes, de la más grave a la menos y las más
  recientes primero, con el conteo por severidad.
- `high_risk`: última evaluación alta de cada par producto–ubicación, por puntaje descendente
  (`score` como cadena decimal 0–100, `level`, `evaluated_at`, `explanation`). Con
  `available: false` todavía no hay evaluaciones de riesgo registradas.
- `pending_purchase_orders`: órdenes pendientes o aprobadas con el mismo formato que
  `GET /api/purchase-orders/`, de la más reciente a la más antigua.

Si el nombre de un producto o ubicación no existe en AdventureWorks, `name` es `null`.

### Motor de reglas (H21)

Exigen sesión (`403 not_authenticated` sin ella); cualquier rol puede consultarlos. Son
cálculos de solo lectura: no modifican existencias, lotes ni órdenes. Las reglas están
descritas en `docs/architecture/reglas_negocio.md`.

#### `GET /api/rules/`

Catálogo de reglas, sin paginar:

```json
[
  {
    "codigo": "lote_vencido",
    "nombre": "Lote vencido",
    "descripcion": "Lote registrado con cantidad restante mayor que cero y fecha de caducidad anterior al día de referencia. …",
    "criterio_severidad": "Siempre crítica.",
    "entidad": "lote",
    "filtra_ubicacion": true
  }
]
```

Códigos: `lote_vencido`, `existencia_bajo_minimo`, `orden_compra_atrasada`.

#### `GET /api/rules/findings/`

Evalúa las reglas y devuelve sus hallazgos de más a menos graves (`critica`, `alta`, `media`,
`baja`).

| Parámetro | Tipo | Descripción |
|---|---|---|
| `regla` | código | Evalúa solo esa regla; por defecto, todas. |
| `fecha_referencia` | `AAAA-MM-DD` | Día contra el que se comparan caducidades y fechas de entrega; por defecto, hoy. Los datos de AdventureWorks son de 2011–2014. |
| `product_id` | entero ≥ 1 | Limita a un producto. |
| `location_id` | entero ≥ 1 | Limita a una ubicación. Solo se evalúan las reglas con `filtra_ubicacion: true`; las demás se omiten y se explica en `notas`. |
| `severidad` | `critica`, `alta`, `media`, `baja` | Devuelve solo los hallazgos de esa severidad (también en `resumen`). |
| `page`, `page_size` | entero | Paginación estándar (máximo 100). |

Respuesta `200`: la envoltura paginada con el contexto de la evaluación.

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "fecha_referencia": "2014-08-20",
  "resumen": [
    {"regla": "lote_vencido", "nombre": "Lote vencido", "hallazgos": 0, "error": null},
    {"regla": "existencia_bajo_minimo", "nombre": "Existencia bajo mínimo", "hallazgos": 1, "error": null},
    {"regla": "orden_compra_atrasada", "nombre": "Orden de compra atrasada", "hallazgos": 0, "error": null}
  ],
  "notas": [],
  "results": [
    {
      "regla": "existencia_bajo_minimo",
      "severidad": "critica",
      "entidad": "producto",
      "entidad_id": "853",
      "product_id": 853,
      "location_id": null,
      "mensaje": "Women's Tights, M tiene 0 unidades en total, por debajo de su nivel de seguridad de 4.",
      "datos": {
        "producto": "Women's Tights, M",
        "existencia_total": 0,
        "nivel_seguridad": 4,
        "faltante": 4,
        "punto_reorden": 3
      }
    }
  ]
}
```

`entidad` es `lote`, `producto` o `linea_orden_compra` (`entidad_id` con el formato
`<orden>-<línea>`). El contenido de `datos` depende de la regla. Si una regla falla, su
`resumen` lleva `error` ("No fue posible evaluar la regla.") y `notas` lo menciona; las demás
reglas se devuelven igual.

Errores `400 validation_error`: código de regla o severidad desconocidos, fecha con otro
formato o identificadores menores que 1.

### Riesgo de desabasto (H23)

Evaluación con lógica difusa por producto y ubicación (variables, funciones de pertenencia,
reglas y escenarios en `docs/ai-evaluation/riesgo_difuso.md`). Exigen sesión
(`403 not_authenticated` sin ella). Los resultados son **cálculos** de apoyo.

#### `GET /api/risks/`

Última evaluación guardada de cada par producto–ubicación, del mayor al menor puntaje. Lo
puede consultar cualquier rol.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `level` | `alto`, `medio`, `bajo` | Solo ese nivel. |
| `product_id` | entero ≥ 1 | Limita a un producto. |
| `location_id` | entero ≥ 1 | Limita a una ubicación. |
| `page`, `page_size` | entero | Paginación estándar (máximo 100). |

Respuesta `200` (envoltura paginada):

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 12,
      "product": {"id": 870, "product_number": "WB-H098", "name": "Water Bottle - 30 oz."},
      "location": {"id": 7, "name": "Finished Goods Storage"},
      "score": "50.00",
      "level": "medio",
      "evaluated_at": "2026-12-08T10:00:00Z",
      "reference_date": "2014-06-30",
      "explanation": "Riesgo medio (50.00/100): cobertura de 3528.0 días (alta), …",
      "variables": {
        "stock": 252,
        "daily_demand": 0.0714,
        "weekly_sales": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6],
        "coverage_days": 3528.0,
        "lead_time_days": 45.0,
        "lead_time_source": "proveedores",
        "vendors": 1,
        "coefficient_of_variation": 3.3166
      },
      "memberships": {
        "cobertura": {"baja": 0.0, "media": 0.0, "alta": 1.0},
        "tiempo_entrega": {"corto": 0.0, "medio": 0.0, "largo": 1.0},
        "variabilidad": {"baja": 0.0, "media": 0.0, "alta": 1.0}
      },
      "activated_rules": [
        {
          "rule": "Si la cobertura es alta, el tiempo de entrega es largo y la variabilidad es alta, el riesgo es medio",
          "risk_term": "medio",
          "activation": 1.0,
          "from_specification": true
        }
      ],
      "missing_data": [],
      "notes": ["Cobertura mayor que 180 días: se evalúa como el máximo.", "…"]
    }
  ]
}
```

`lead_time_source` es `proveedores` (promedio de `averageleadtime`) o `fabricacion`
(`daystomanufacture`). Errores `400 validation_error`: nivel desconocido o identificadores
no válidos.

#### `POST /api/risks/evaluate/`

Calcula el riesgo de las filas de inventario que cumplen los filtros y, por defecto, lo
guarda en `app.app_evaluacion_riesgo`. Requiere rol **administrador** o **encargado**
(`403 permission_denied` para analista) y cabecera `X-CSRFToken`.

| Campo | Tipo | Descripción |
|---|---|---|
| `product_id` | entero ≥ 1 | Opcional. |
| `location_id` | entero ≥ 1 | Opcional. |
| `reference_date` | `AAAA-MM-DD` | Fin de la ventana de 12 semanas; por defecto, el último día con ventas. |
| `persist` | booleano | `true` por defecto. Con `false` solo calcula. |
| `limit` | entero 1–100 | Filas devueltas en `results` y `not_evaluated_results` (20 por defecto). Los conteos son completos. |

Respuesta `201` si se guardó o `200` con `persist: false`:

```json
{
  "reference_date": "2014-06-30",
  "window": {"inicio": "2014-04-08", "fin": "2014-06-30", "semanas": 12},
  "thresholds": {"coverage_critical_days": 7.0, "coverage_low_days": 30.0, "high_variability": 1.0},
  "persisted": true,
  "evaluated": 281,
  "not_evaluated": 788,
  "by_level": {"alto": 12, "medio": 96, "bajo": 173},
  "results": [{"id": 13, "product": {"…": "…"}, "score": 90.0, "level": "alto", "…": "…"}],
  "not_evaluated_results": [
    {
      "id": null,
      "product": {"id": 1, "product_number": "AR-5381", "name": "Adjustable Race"},
      "location": {"id": 1, "name": "Tool Crib"},
      "score": null,
      "level": null,
      "missing_data": ["Sin ventas del producto en la ventana: la cobertura es indefinida y el coeficiente de variación no está disponible."],
      "…": "…"
    }
  ]
}
```

Cada fila de `results` tiene la misma forma que en `GET /api/risks/`, con `score` numérico.
Las filas sin datos suficientes no se guardan. Errores `400 validation_error`: fecha con otro
formato, `limit` fuera de rango o identificadores no válidos.

#### `GET /api/risks/config/` · `PUT /api/risks/config/` (H25)

Umbrales que parametrizan las funciones de pertenencia del riesgo difuso. Cualquier rol
autenticado los consulta; solo **administrador** los cambia (`403 permission_denied` para los
demás) con `PUT` y cabecera `X-CSRFToken`.

Respuesta `200` (igual para `GET` y `PUT`):

```json
{
  "source": "configuracion",
  "thresholds": {"coverage_critical_days": 10.0, "coverage_low_days": 45.0, "high_variability": 1.5},
  "active": {
    "id": 3,
    "coverage_critical_days": "10.00",
    "coverage_low_days": "45.00",
    "high_variability": "1.50",
    "active": true,
    "created_at": "2026-12-08T10:00:00Z"
  },
  "defaults": {"coverage_critical_days": 7.0, "coverage_low_days": 30.0, "high_variability": 1.0},
  "limits": {"coverage_max_days": 180.0, "variability_max": 3.0},
  "history": [{"id": 3, "…": "…", "active": true}, {"id": 2, "…": "…", "active": false}]
}
```

- `source` es `predeterminado` (con `active: null`) mientras no se haya guardado ninguna
  configuración. `history` lista las 10 más recientes.
- `PUT` recibe `coverage_critical_days`, `coverage_low_days` y `high_variability` (decimales
  con 2 cifras). Activa una configuración nueva y deja la anterior inactiva en el historial.
  No recalcula las evaluaciones guardadas: se aplica en la próxima evaluación.
- Errores `400 validation_error`:
  - `coverage_critical_days` ≤ 0.
  - `coverage_low_days` ≥ 180 o no mayor que la crítica.
  - `high_variability` fuera de (0, 3].

### Pronóstico de demanda (H24)

#### `GET /api/forecasts/`

Pronósticos de demanda guardados: el más reciente de cada producto, método y ventana, de
mayor a menor demanda estimada. Exige sesión (`403 not_authenticated` sin ella); cualquier
rol puede consultarlo. Son **estimaciones exploratorias** (`kind: "pronostico"`), no datos
históricos. Se generan con `python manage.py generate_forecasts` (método, cálculo y
evaluación en `docs/ai-evaluation/pronostico_demanda.md`).

| Parámetro | Tipo | Descripción |
|---|---|---|
| `product_id` | entero ≥ 1 | Limita a un producto. |
| `method` | `promedio_movil`, `ingenuo` | Limita a un método. |
| `page`, `page_size` | entero | Paginación estándar (máximo 100). |

Respuesta `200` (envoltura paginada):

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 5,
      "kind": "pronostico",
      "product": {"id": 870, "product_number": "WB-H098", "name": "Water Bottle - 30 oz."},
      "location_id": null,
      "method": "promedio_movil",
      "window": 3,
      "horizon_days": 30,
      "estimated_demand": "391.98",
      "generated_at": "2026-12-08T10:00:00Z",
      "cutoff_date": "2014-06-30",
      "period": "mes",
      "daily_demand": 13.0659,
      "months_used": [
        {"month": "2014-04", "units": 386, "days": 30},
        {"month": "2014-05", "units": 642, "days": 31},
        {"month": "2014-06", "units": 161, "days": 30}
      ],
      "history": [{"month": "2013-07", "units": 603}, "…", {"month": "2014-06", "units": 161}],
      "evaluation": {
        "holdout_months": 3,
        "start": "2014-04",
        "end": "2014-06",
        "method": {"n": 3, "mae": 215.6556, "rmse": 261.4227, "wape": 0.5441, "actual_total": 1189.0, "forecast_total": 1732.03},
        "naive": {"n": 3, "mae": 436.3656, "rmse": 474.0253, "wape": 1.101, "actual_total": 1189.0, "forecast_total": 2498.1},
        "beats_naive": true
      },
      "notes": []
    }
  ]
}
```

- `estimated_demand` son las unidades estimadas para los próximos `horizon_days` días
  (`daily_demand × horizon_days`). `window` es nulo para el método `ingenuo`.
- `location_id` es nulo: las ventas de AdventureWorks no tienen ubicación y el pronóstico es
  por producto.
- `evaluation` es nulo si el historial no alcanza para reservar meses; `wape` es nulo si la
  demanda real del periodo reservado fue 0.
- `history` muestra hasta los últimos 12 meses con registro.

Errores `400 validation_error`: método desconocido o identificador no válido.
