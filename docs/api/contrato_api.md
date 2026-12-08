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
| `conversation_id` | UUID o `null` | No | Identificador de la conversación. Si se omite se genera uno nuevo. |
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
- **H15 no persiste conversaciones ni ejecuta herramientas**: `tools_used` y `sources` van
  vacíos y `data.items` no contiene resultados. La persistencia y la auditoría llegan en
  H18; las herramientas de consulta, en H17. Por eso `conversation_id` se conserva tal cual
  pero todavía no recupera historial.
- Errores: `400 validation_error` (mensaje vacío, demasiado largo o `conversation_id`
  inválido), `403 not_authenticated` o `csrf_failed`, y `503 agent_unavailable` si el
  proveedor no está configurado o falla. El detalle interno del fallo nunca se expone.

Se documentarán aquí al implementarse: productos, existencias, movimientos, riesgo,
pronóstico, proveedores, documentos e historial de conversaciones (H05–H28).

### `GET /api/agent/conversations/`

> **Estado:** contrato acordado para H18. La interfaz de H16 ya lo consume; si el recurso
> todavía no existe, el panel de historial muestra un aviso y conserva las conversaciones de
> la sesión en memoria.

Exige sesión. Devuelve las conversaciones del usuario autenticado con el envelope de lista
paginada (`page`, `page_size`). Los elementos corresponden a `app_conversacion`
(`id`, usuario, `titulo`, `created_at`).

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

> **Estado:** contrato acordado para H18; H16 lo usa al seleccionar una conversación.

Exige sesión y que la conversación pertenezca al usuario. Devuelve el detalle con sus
mensajes (`app_mensaje`: `id`, `rol`, `contenido`, `created_at`). `role` es `user` o
`assistant`; `tools_used` y `sources` son opcionales.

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

