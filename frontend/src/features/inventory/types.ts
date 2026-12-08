export interface ProductRef {
  id: number
  product_number: string
  name: string
}

export interface LocationRef {
  id: number
  name: string
}

/** Fila de `GET /api/inventory/`: foto de `production.productinventory`. */
export interface InventoryRow {
  product: ProductRef
  location: LocationRef
  quantity: number
  shelf: string
  bin: number
  modified_date: string
}

export interface InventoryFilters {
  productId: number | null
  locationId: number | null
  page: number
  pageSize: number
}
