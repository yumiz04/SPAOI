import type { DataKind } from '../../components/DataKindChip'
import { apiFetch } from '../../services/apiClient'
import type { PurchaseOrder } from '../purchases/api'

export type Severity = 'baja' | 'media' | 'alta' | 'critica'

export interface DashboardRef {
  id: number
  name: string | null
}

export interface DashboardProductRef extends DashboardRef {
  product_number: string | null
}

/** Indicador de `GET /api/dashboard/summary/`; `value` es null si no está disponible. */
export interface Kpi {
  key: string
  label: string
  value: number | null
  kind: DataKind
  description: string
  source: string
}

export interface ExpiryAlert {
  id: number
  product: DashboardProductRef
  location: DashboardRef
  severity: Severity
  message: string
  created_at: string
}

export interface HighRiskItem {
  id: number
  product: DashboardProductRef
  location: DashboardRef
  /** Cadena decimal entre 0 y 100. */
  score: string
  level: string
  evaluated_at: string
  explanation: string
}

export interface DashboardSummary {
  generated_at: string
  reference_date: string
  kpis: Kpi[]
  expiry_alerts: {
    kind: DataKind
    total: number
    by_severity: Record<Severity, number>
    results: ExpiryAlert[]
  }
  high_risk: {
    kind: DataKind
    available: boolean
    total: number | null
    results: HighRiskItem[]
  }
  pending_purchase_orders: {
    kind: DataKind
    total: number
    results: PurchaseOrder[]
  }
}

export const dashboardKeys = {
  summary: ['dashboard', 'summary'] as const,
}

export function getDashboardSummary(): Promise<DashboardSummary> {
  return apiFetch<DashboardSummary>('/api/dashboard/summary/')
}
