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

Al iniciar sesión Django rota el token CSRF: el cliente **debe** usar el `csrfToken` de esta
respuesta para las siguientes escrituras. La cookie `sessionid` es `HttpOnly` y
`SameSite=Lax` (en producción también `Secure`).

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

1. `GET /api/auth/csrf/` → guarda la cookie `csrftoken`.
2. `POST /api/auth/login/` con `X-CSRFToken` → crea la cookie de sesión.
3. Toda escritura posterior envía `X-CSRFToken` con el token vigente.
4. `POST /api/auth/logout/` con `X-CSRFToken` → `204`.

En desarrollo, Vite hace proxy de `/api/...` hacia Django para que las cookies sean del mismo
origen. En producción, frontend y API se sirven bajo el mismo dominio mediante proxy inverso.

## Endpoints de dominio

Se documentarán aquí al implementarse: productos, existencias, movimientos, riesgo,
pronóstico, proveedores, documentos y agente (H05–H28).
