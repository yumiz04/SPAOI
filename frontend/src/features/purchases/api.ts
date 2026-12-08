import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'

export type PurchaseStatus = 1 | 2 | 3 | 4

/** Fila de `GET /api/purchase-orders/`. */
export interface PurchaseOrder {
  id: number
  order_date: string
  ship_date: string | null
  vendor: { id: number; name: string }
  status: PurchaseStatus
  status_label: string
  /** Cadena decimal: subtotal + impuesto + flete. */
  total: string
  units_ordered: number
  units_received: number
}

/** `pending` agrupa los estados 1 y 2; un número filtra un estado concreto. */
export type PurchaseStatusFilter = 'pending' | PurchaseStatus | null

export interface PurchaseFilters {
  status: PurchaseStatusFilter
  vendorId: number | null
  page: number
  pageSize: number
}

export const purchaseKeys = {
  list: (filters: PurchaseFilters) => ['purchase-orders', filters] as const,
}

export function listPurchaseOrders(
  filters: PurchaseFilters,
): Promise<PaginatedResponse<PurchaseOrder>> {
  const query = toQueryString({
    pending: filters.status === 'pending' ? 'true' : null,
    status: typeof filters.status === 'number' ? filters.status : null,
    vendor_id: filters.vendorId,
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<PurchaseOrder>>(`/api/purchase-orders/${query}`)
}
