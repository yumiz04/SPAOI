import { useSearchParams } from 'react-router-dom'

export type UrlFilterChanges = Record<string, string | number | null>

/**
 * Lee y actualiza filtros guardados en la query string. Un valor vacío o
 * `null` elimina el parámetro; por defecto cualquier cambio vuelve a la página 1.
 */
export function useUrlFilters() {
  const [params, setParams] = useSearchParams()

  function update(changes: UrlFilterChanges, { resetPage = true } = {}) {
    setParams(
      (current) => {
        const next = new URLSearchParams(current)
        for (const [key, value] of Object.entries(changes)) {
          if (value === null || value === '') {
            next.delete(key)
          } else {
            next.set(key, String(value))
          }
        }
        if (resetPage) {
          next.delete('page')
        }
        return next
      },
      { replace: true },
    )
  }

  return { params, update }
}
