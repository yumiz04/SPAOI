import { QueryClient } from '@tanstack/react-query'

/**
 * Crea una instancia nueva de caché. En la app se crea una sola vez; en las
 * pruebas cada render usa la suya para no filtrar estado entre casos.
 */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        refetchOnWindowFocus: false,
      },
      mutations: {
        retry: false,
      },
    },
  })
}
