/** Referencia `{id, name}` de categoría o subcategoría. */
export interface NamedRef {
  id: number
  name: string
}

/** Fila de `GET /api/products/`. */
export interface ProductListItem {
  id: number
  product_number: string
  name: string
  color: string | null
  size: string | null
  /** Cadena decimal. */
  list_price: string
  category: NamedRef | null
  subcategory: NamedRef | null
  is_discontinued: boolean
  sell_end_date: string | null
}

export interface UnitMeasure {
  code: string
  name: string
}

/** Respuesta de `GET /api/products/{id}/`. */
export interface ProductDetail extends Omit<ProductListItem, 'subcategory'> {
  subcategory: (NamedRef & { category: NamedRef | null }) | null
  make_flag: boolean
  finished_goods_flag: boolean
  standard_cost: string
  safety_stock_level: number
  reorder_point: number
  weight: string | null
  size_unit_measure: UnitMeasure | null
  weight_unit_measure: UnitMeasure | null
  days_to_manufacture: number
  product_line: string | null
  product_class: string | null
  style: string | null
  sell_start_date: string | null
  discontinued_date: string | null
  modified_date: string
}

/** Fila de `GET /api/categories/`. */
export interface Category extends NamedRef {
  subcategories: NamedRef[]
}

export interface ProductFilters {
  search: string
  categoryId: number | null
  subcategoryId: number | null
  page: number
  pageSize: number
}
