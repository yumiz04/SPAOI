import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'
import type { InventoryFilters, InventoryRow, LocationRef } from './types'

export const inventoryKeys = {
  rows: (filters: InventoryFilters) => ['inventory', 'rows', filters] as const,
  locations: ['inventory', 'locations'] as const,
}

export function listInventory(filters: InventoryFilters): Promise<PaginatedResponse<InventoryRow>> {
  const query = toQueryString({
    product_id: filters.productId,
    location_id: filters.locationId,
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<InventoryRow>>(`/api/inventory/${query}`)
}

/** AdventureWorks tiene 14 ubicaciones: una página de 100 las trae todas. */
export function listLocations(): Promise<PaginatedResponse<LocationRef>> {
  return apiFetch<PaginatedResponse<LocationRef>>('/api/locations/?page_size=100')
}
