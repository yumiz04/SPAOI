import { HttpResponse, http } from 'msw'
import type { AuthUser } from '../features/auth/types'
import { DASHBOARD_SUMMARY } from './fixtures'

const origin = window.location.origin

/** Convierte una ruta de la API en la URL absoluta que usa `fetch` en jsdom. */
export function api(path: string): string {
  return new URL(path, origin).toString()
}

export const TEST_USER: AuthUser = {
  id: 7,
  username: 'analista',
  email: 'analista@example.com',
  first_name: 'Ana',
  last_name: 'Lista',
  full_name: 'Ana Lista',
  roles: ['analista'],
  is_staff: false,
  is_superuser: false,
}

export const TEST_PASSWORD = 'Clave-segura-123'

export function errorResponse(code: string, message: string, status: number): Response {
  return HttpResponse.json({ error: { code, message, details: null } }, { status })
}

export const handlers = [
  http.get(api('/api/auth/me/'), () =>
    errorResponse('not_authenticated', 'Se requiere autenticación.', 403),
  ),
  http.get(api('/api/auth/csrf/'), () => HttpResponse.json({ csrfToken: 'csrf-from-endpoint' })),
  http.post(api('/api/auth/login/'), async ({ request }) => {
    const body = (await request.json()) as { username?: string; password?: string }
    if (body.username !== TEST_USER.username || body.password !== TEST_PASSWORD) {
      return errorResponse('invalid_credentials', 'Credenciales inválidas.', 400)
    }
    return HttpResponse.json({ user: TEST_USER, csrfToken: 'rotated-csrf-token' })
  }),
  http.post(api('/api/auth/logout/'), () => new HttpResponse(null, { status: 204 })),
  // Página de inicio tras el login: las pruebas que no la ejercitan reciben un resumen fijo.
  http.get(api('/api/dashboard/summary/'), () => HttpResponse.json(DASHBOARD_SUMMARY)),
]
