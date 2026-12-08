export const PAGE_SIZE_OPTIONS = [10, 20, 50, 100]
export const DEFAULT_PAGE_SIZE = 20

/** Normaliza el tamaño de página leído de la URL a una de las opciones admitidas. */
export function normalizePageSize(value: number | null): number {
  return value !== null && PAGE_SIZE_OPTIONS.includes(value) ? value : DEFAULT_PAGE_SIZE
}
