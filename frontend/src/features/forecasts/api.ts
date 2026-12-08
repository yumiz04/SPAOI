import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'
import type { ProductRef } from '../inventory/types'

export type ForecastMethod = 'promedio_movil' | 'ingenuo'

export interface MonthUnits {
  /** `YYYY-MM`. */
  month: string
  units: number
}

export interface ErrorMetrics {
  n: number
  mae: number
  rmse: number
  /** `null` si la demanda real del periodo reservado fue 0. */
  wape: number | null
  actual_total: number
  forecast_total: number
}

export interface HoldoutEvaluation {
  holdout_months: number
  start: string
  end: string
  method: ErrorMetrics
  naive: ErrorMetrics | null
  beats_naive: boolean | null
}

/** Fila de `GET /api/forecasts/`. */
export interface Forecast {
  id: number
  kind: 'pronostico'
  product: ProductRef | null
  location_id: number | null
  method: ForecastMethod
  window: number | null
  horizon_days: number
  /** Decimal en cadena: unidades para los próximos `horizon_days` días. */
  estimated_demand: string
  generated_at: string
  cutoff_date: string | null
  period: string | null
  daily_demand: number | null
  months_used: (MonthUnits & { days: number })[]
  history: MonthUnits[]
  evaluation: HoldoutEvaluation | null
  notes: string[]
}

export interface ForecastFilters {
  productId: number | null
  method: ForecastMethod | null
  page: number
  pageSize: number
}

export const METHOD_LABELS: Record<ForecastMethod, string> = {
  promedio_movil: 'Promedio móvil',
  ingenuo: 'Ingenuo (último mes)',
}

export const forecastKeys = {
  list: (filters: ForecastFilters) => ['forecasts', filters] as const,
}

export function listForecasts(filters: ForecastFilters): Promise<PaginatedResponse<Forecast>> {
  const query = toQueryString({
    product_id: filters.productId,
    method: filters.method,
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<Forecast>>(`/api/forecasts/${query}`)
}
