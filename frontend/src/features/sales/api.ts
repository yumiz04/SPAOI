import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'
import type { ProductRef } from '../inventory/types'

/** Fila de `GET /api/sales/`: ventas agregadas por producto en el periodo. */
export interface SalesSummary {
  product: ProductRef
  units_sold: number
  orders: number
  /** Cadena decimal en la moneda de cada pedido (no convertida). */
  line_amount: string
}

/** Mes de `GET /api/sales/trend/`. */
export interface SalesTrendPoint {
  month: string
  units_sold: number
  orders: number
}

export interface SalesTrend {
  date_from: string
  date_to: string
  product_id: number | null
  results: SalesTrendPoint[]
}

export interface SalesPeriod {
  dateFrom: string
  dateTo: string
  productId: number | null
}

export const salesKeys = {
  list: (period: SalesPeriod, page: number, pageSize: number) =>
    ['sales', 'list', period, page, pageSize] as const,
  trend: (period: SalesPeriod) => ['sales', 'trend', period] as const,
}

function periodParams(period: SalesPeriod) {
  return { date_from: period.dateFrom, date_to: period.dateTo, product_id: period.productId }
}

export function listSales(
  period: SalesPeriod,
  page: number,
  pageSize: number,
): Promise<PaginatedResponse<SalesSummary>> {
  const query = toQueryString({ ...periodParams(period), page, page_size: pageSize })
  return apiFetch<PaginatedResponse<SalesSummary>>(`/api/sales/${query}`)
}

export function getSalesTrend(period: SalesPeriod): Promise<SalesTrend> {
  return apiFetch<SalesTrend>(`/api/sales/trend/${toQueryString(periodParams(period))}`)
}
