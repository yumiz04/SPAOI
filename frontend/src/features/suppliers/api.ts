import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'

/** Fila de `GET /api/suppliers/`. */
export interface Supplier {
  id: number
  name: string
  account_number: string
  credit_rating: number
  preferred: boolean
  active: boolean
  product_count: number
  /** Lead time declarado (`productvendor.averageleadtime`), cadena decimal. */
  average_lead_time_days: string | null
  min_lead_time_days: number | null
  max_lead_time_days: number | null
  /** Promedio real de `shipdate - orderdate` de sus órdenes, cadena decimal. */
  historical_average_lead_time_days: string | null
}

export interface SupplierFilters {
  search: string
  active: boolean | null
  page: number
  pageSize: number
}

export const supplierKeys = {
  list: (filters: SupplierFilters) => ['suppliers', filters] as const,
}

export function listSuppliers(filters: SupplierFilters): Promise<PaginatedResponse<Supplier>> {
  const query = toQueryString({
    search: filters.search.trim(),
    active: filters.active === null ? null : String(filters.active),
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<Supplier>>(`/api/suppliers/${query}`)
}
