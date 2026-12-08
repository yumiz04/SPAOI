import { HttpResponse, http } from 'msw'
import type { AuthUser } from '../features/auth/types'
import { api, TEST_USER } from './handlers'
import { server } from './server'

/** Simula una sesión iniciada con `GET /api/auth/me/`. */
export function authenticateAs(overrides: Partial<AuthUser> = {}) {
  server.use(
    http.get(api('/api/auth/me/'), () => HttpResponse.json({ ...TEST_USER, ...overrides })),
  )
}
