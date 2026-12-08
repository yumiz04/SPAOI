import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'
import type { ProductRef } from '../inventory/types'

/** Fila de `GET /api/movements/` (`production.transactionhistory`). */
export interface Movement {
  id: number
  product: ProductRef
  date: string
  transaction_type: 'S' | 'P' | 'W'
  transaction_type_label: string
  direction: 'entrada' | 'salida'
  quantity: number
  reference_order_id: number
  reference_order_line_id: number
  /** Cadena decimal. */
  unit_cost: string
}

export interface MovementFilters {
  productId: number
  dateFrom: string
  dateTo: string
  page: number
  pageSize: number
}

export const movementKeys = {
  list: (filters: MovementFilters) => ['movements', filters] as const,
}

export function listMovements(filters: MovementFilters): Promise<PaginatedResponse<Movement>> {
  const query = toQueryString({
    product_id: filters.productId,
    date_from: filters.dateFrom,
    date_to: filters.dateTo,
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<Movement>>(`/api/movements/${query}`)
}
