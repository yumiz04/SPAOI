import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'
import type { LocationRef, ProductRef } from '../inventory/types'

export type ExpiryStatus = 'sin_caducidad' | 'caducado' | 'proximo' | 'vigente'

/** Fila de `GET /api/lots/`. */
export interface Lot {
  id: number
  lot_code: string
  /** `null` si el producto ya no existe en AdventureWorks. */
  product: ProductRef | null
  location: LocationRef | null
  received_at: string
  expires_at: string | null
  /** Cantidad restante del lote. */
  quantity: number
  days_to_expiry: number | null
  expiry_status: ExpiryStatus
  created_at: string
  updated_at: string
}

export interface LotFilters {
  expiryStatus: ExpiryStatus | null
  locationId: number | null
  page: number
  pageSize: number
}

export const lotKeys = {
  list: (filters: LotFilters) => ['lots', filters] as const,
}

export function listLots(filters: LotFilters): Promise<PaginatedResponse<Lot>> {
  const query = toQueryString({
    expiry_status: filters.expiryStatus,
    location_id: filters.locationId,
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<Lot>>(`/api/lots/${query}`)
}
