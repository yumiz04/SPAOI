import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'
import type { Category, ProductDetail, ProductFilters, ProductListItem } from './types'

export const catalogKeys = {
  products: (filters: ProductFilters) => ['catalog', 'products', filters] as const,
  product: (id: number) => ['catalog', 'product', id] as const,
  categories: ['catalog', 'categories'] as const,
}

export function listProducts(filters: ProductFilters): Promise<PaginatedResponse<ProductListItem>> {
  const query = toQueryString({
    search: filters.search.trim(),
    category_id: filters.categoryId,
    subcategory_id: filters.subcategoryId,
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<ProductListItem>>(`/api/products/${query}`)
}

export function getProduct(id: number): Promise<ProductDetail> {
  return apiFetch<ProductDetail>(`/api/products/${id}/`)
}

/** Son 4 categorías: una página de 100 las trae todas. */
export function listCategories(): Promise<PaginatedResponse<Category>> {
  return apiFetch<PaginatedResponse<Category>>('/api/categories/?page_size=100')
}
