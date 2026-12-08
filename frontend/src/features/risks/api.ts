import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'
import type { LocationRef, ProductRef } from '../inventory/types'

export type RiskLevel = 'alto' | 'medio' | 'bajo'

export interface RiskVariables {
  stock: number
  daily_demand: number
  weekly_sales: number[]
  coverage_days: number | null
  lead_time_days: number | null
  lead_time_source: 'proveedores' | 'fabricacion' | null
  vendors: number
  coefficient_of_variation: number | null
}

export interface ActivatedRule {
  rule: string
  risk_term: string
  /** Fracción 0–1 de la activación total. */
  activation: number
  /** La regla está en la tabla §8.4 de la especificación. */
  from_specification: boolean
}

/** Fila de `GET /api/risks/`: evaluación guardada del motor difuso. */
export interface RiskEvaluation {
  id: number
  product: ProductRef | null
  location: LocationRef | null
  /** Decimal en cadena, 0–100. */
  score: string
  level: RiskLevel
  evaluated_at: string
  reference_date: string | null
  explanation: string
  variables: RiskVariables | null
  memberships: Record<string, Record<string, number>>
  activated_rules: ActivatedRule[]
  missing_data: string[]
  notes: string[]
}

export interface RiskFilters {
  level: RiskLevel | null
  productId: number | null
  locationId: number | null
  page: number
  pageSize: number
}

export interface Thresholds {
  coverage_critical_days: number
  coverage_low_days: number
  high_variability: number
}

export interface RiskConfiguration {
  id: number
  coverage_critical_days: string
  coverage_low_days: string
  high_variability: string
  active: boolean
  created_at: string
}

/** `GET /api/risks/config/`. */
export interface RiskThresholdsInfo {
  source: 'configuracion' | 'predeterminado'
  thresholds: Thresholds
  active: RiskConfiguration | null
  defaults: Thresholds
  limits: { coverage_max_days: number; variability_max: number }
  history: RiskConfiguration[]
}

export interface ThresholdsUpdate {
  coverage_critical_days: string
  coverage_low_days: string
  high_variability: string
}

/** Resumen de `POST /api/risks/evaluate/` que muestra la interfaz. */
export interface RiskEvaluateResult {
  reference_date: string
  persisted: boolean
  evaluated: number
  not_evaluated: number
  by_level: Record<RiskLevel, number>
}

export const riskKeys = {
  all: ['risks'] as const,
  list: (filters: RiskFilters) => ['risks', 'list', filters] as const,
  thresholds: ['risks', 'thresholds'] as const,
}

export function listRisks(filters: RiskFilters): Promise<PaginatedResponse<RiskEvaluation>> {
  const query = toQueryString({
    level: filters.level,
    product_id: filters.productId,
    location_id: filters.locationId,
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<RiskEvaluation>>(`/api/risks/${query}`)
}

/** Evalúa todo el inventario y guarda el resultado (administrador o encargado). */
export function evaluateRisks(): Promise<RiskEvaluateResult> {
  return apiFetch<RiskEvaluateResult>('/api/risks/evaluate/', {
    method: 'POST',
    body: { persist: true, limit: 1 },
  })
}

export function getThresholds(): Promise<RiskThresholdsInfo> {
  return apiFetch<RiskThresholdsInfo>('/api/risks/config/')
}

export function updateThresholds(values: ThresholdsUpdate): Promise<RiskThresholdsInfo> {
  return apiFetch<RiskThresholdsInfo>('/api/risks/config/', { method: 'PUT', body: values })
}
