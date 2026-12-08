const SAFE_METHODS = new Set(['GET', 'HEAD', 'OPTIONS'])
const CSRF_COOKIE = 'csrftoken'

interface ErrorEnvelope {
  error?: {
    code?: string
    message?: string
    details?: unknown
  }
}

export interface ApiRequestOptions {
  method?: string
  body?: unknown
  signal?: AbortSignal
  headers?: HeadersInit
}

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details?: unknown

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

function resolveUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) {
    return path
  }
  return new URL(path, window.location.origin).toString()
}

function readCookie(name: string): string | null {
  const prefix = `${name}=`
  const cookie = document.cookie.split('; ').find((item) => item.startsWith(prefix))
  if (!cookie) {
    return null
  }
  const value = decodeURIComponent(cookie.slice(prefix.length))
  return value || null
}

async function fetchCsrfToken(): Promise<string> {
  const response = await fetch(resolveUrl('/api/auth/csrf/'), {
    credentials: 'include',
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) {
    throw new ApiError(response.status, 'csrf_failed', 'No se pudo obtener el token CSRF.')
  }
  const payload = (await response.json()) as { csrfToken?: string }
  if (!payload.csrfToken) {
    throw new ApiError(response.status, 'csrf_failed', 'El servidor no devolvió el token CSRF.')
  }
  return payload.csrfToken
}

/**
 * La cookie `csrftoken` la escribe Django y es legible por JavaScript. Se lee
 * en cada escritura porque Django la rota al iniciar sesión.
 */
async function csrfToken(): Promise<string> {
  const token = readCookie(CSRF_COOKIE)
  return token ?? fetchCsrfToken()
}

async function readJson(response: Response): Promise<unknown> {
  const contentType = response.headers.get('content-type') ?? ''
  if (!contentType.includes('application/json')) {
    return null
  }
  try {
    return await response.json()
  } catch {
    return null
  }
}

function toApiError(status: number, payload: unknown): ApiError {
  const error = (payload as ErrorEnvelope | null)?.error
  return new ApiError(
    status,
    error?.code ?? 'error',
    error?.message ?? `La solicitud falló (${status}).`,
    error?.details,
  )
}

/**
 * Cliente HTTP de la SPA: cookies de sesión (`credentials: include`) y token
 * CSRF en la cabecera `X-CSRFToken`. Nunca usa `localStorage`.
 */
export async function apiFetch<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const method = (options.method ?? 'GET').toUpperCase()
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')

  // Con FormData el navegador fija `multipart/form-data` y su boundary.
  const isForm = options.body instanceof FormData
  if (options.body !== undefined && !isForm) {
    headers.set('Content-Type', 'application/json')
  }
  if (!SAFE_METHODS.has(method)) {
    headers.set('X-CSRFToken', await csrfToken())
  }

  const response = await fetch(resolveUrl(path), {
    method,
    headers,
    body:
      options.body === undefined
        ? undefined
        : isForm
          ? (options.body as FormData)
          : JSON.stringify(options.body),
    credentials: 'include',
    signal: options.signal,
  })

  if (response.status === 204) {
    return undefined as T
  }

  const payload = await readJson(response)
  if (!response.ok) {
    throw toApiError(response.status, payload)
  }
  return payload as T
}
