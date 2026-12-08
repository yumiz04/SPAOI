interface RedirectLocation {
  pathname?: string
  search?: string
  hash?: string
}

interface RedirectState {
  from?: RedirectLocation
}

/**
 * Destino al que volver tras el login. Si no hay origen válido (o es el
 * propio login), se entra al dashboard.
 */
export function redirectTarget(state: unknown): string {
  const from = (state as RedirectState | null)?.from
  if (!from?.pathname || from.pathname === '/login') {
    return '/dashboard'
  }
  return `${from.pathname}${from.search ?? ''}${from.hash ?? ''}`
}
