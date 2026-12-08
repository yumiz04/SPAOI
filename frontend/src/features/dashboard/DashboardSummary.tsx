import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { type DataKind, DataKindChip } from '../../components/DataKindChip'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { formatDate, formatDecimal, formatInteger } from '../../services/format'
import {
  type DashboardProductRef,
  type DashboardRef,
  type DashboardSummary as Summary,
  dashboardKeys,
  getDashboardSummary,
  type Kpi,
  type Severity,
} from './api'

const SEVERITY: Record<
  Severity,
  { label: string; color: 'default' | 'info' | 'warning' | 'error' }
> = {
  critica: { label: 'Crítica', color: 'error' },
  alta: { label: 'Alta', color: 'warning' },
  media: { label: 'Media', color: 'info' },
  baja: { label: 'Baja', color: 'default' },
}

function productLabel(product: DashboardProductRef): string {
  return product.name ?? `Producto ${product.id}`
}

function locationLabel(location: DashboardRef): string {
  return location.name ?? `Ubicación ${location.id}`
}

function KpiCard({ kpi }: { kpi: Kpi }) {
  return (
    <Card variant="outlined" component="section" aria-label={`Indicador: ${kpi.label}`}>
      <CardContent>
        <Stack
          direction="row"
          sx={{ justifyContent: 'space-between', alignItems: 'start', gap: 1 }}
        >
          <Typography variant="body2" color="text.secondary">
            {kpi.label}
          </Typography>
          <DataKindChip kind={kpi.kind} />
        </Stack>
        <Typography variant="h4" component="p" sx={{ my: 1 }}>
          {kpi.value === null ? 'No disponible' : formatInteger(kpi.value)}
        </Typography>
        <Tooltip title={`Fuente: ${kpi.source}`}>
          <Typography variant="caption" color="text.secondary">
            {kpi.description}
          </Typography>
        </Tooltip>
      </CardContent>
    </Card>
  )
}

interface PanelProps {
  title: string
  kind: DataKind
  subtitle: string
  action?: ReactNode
  children: ReactNode
}

function Panel({ title, kind, subtitle, action, children }: PanelProps) {
  return (
    <Paper component="section" aria-label={title} sx={{ p: 2 }}>
      <Stack direction="row" sx={{ alignItems: 'center', gap: 1, flexWrap: 'wrap', mb: 1.5 }}>
        <Typography component="h2" variant="h6">
          {title}
        </Typography>
        <DataKindChip kind={kind} />
        <Box sx={{ flexGrow: 1 }} />
        {action}
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
        {subtitle}
      </Typography>
      {children}
    </Paper>
  )
}

function ExpiryAlertsPanel({ panel }: { panel: Summary['expiry_alerts'] }) {
  const severities = (['critica', 'alta', 'media', 'baja'] as const).filter(
    (severity) => panel.by_severity[severity] > 0,
  )
  return (
    <Panel
      title="Alertas de caducidad"
      kind={panel.kind}
      subtitle={`${formatInteger(panel.total)} pendientes de revisar`}
      action={
        <Button component={RouterLink} to="/lots" size="small">
          Ver lotes
        </Button>
      }
    >
      {panel.results.length === 0 ? (
        <EmptyState message="No hay alertas de caducidad pendientes." />
      ) : (
        <>
          <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap', mb: 1 }}>
            {severities.map((severity) => (
              <Chip
                key={severity}
                size="small"
                color={SEVERITY[severity].color}
                label={`${SEVERITY[severity].label}: ${formatInteger(panel.by_severity[severity])}`}
              />
            ))}
          </Stack>
          <Table size="small" aria-label="Alertas de caducidad pendientes">
            <TableHead>
              <TableRow>
                <TableCell>Severidad</TableCell>
                <TableCell>Producto</TableCell>
                <TableCell>Ubicación</TableCell>
                <TableCell>Detalle</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {panel.results.map((alert) => (
                <TableRow key={alert.id}>
                  <TableCell>
                    <Chip
                      size="small"
                      color={SEVERITY[alert.severity].color}
                      label={SEVERITY[alert.severity].label}
                    />
                  </TableCell>
                  <TableCell>{productLabel(alert.product)}</TableCell>
                  <TableCell>{locationLabel(alert.location)}</TableCell>
                  <TableCell>{alert.message}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </>
      )}
    </Panel>
  )
}

function HighRiskPanel({ panel }: { panel: Summary['high_risk'] }) {
  const subtitle = panel.available
    ? `${formatInteger(panel.total ?? 0)} productos y ubicaciones con riesgo alto`
    : 'Sin evaluaciones de riesgo registradas'
  return (
    <Panel title="Productos en riesgo alto" kind={panel.kind} subtitle={subtitle}>
      {!panel.available ? (
        <EmptyState message="Todavía no hay evaluaciones de riesgo de desabasto; el indicador no está disponible." />
      ) : panel.results.length === 0 ? (
        <EmptyState message="Ningún producto tiene riesgo alto en su evaluación más reciente." />
      ) : (
        <Table size="small" aria-label="Productos en riesgo alto">
          <TableHead>
            <TableRow>
              <TableCell>Producto</TableCell>
              <TableCell>Ubicación</TableCell>
              <TableCell align="right">Puntaje</TableCell>
              <TableCell>Explicación</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {panel.results.map((risk) => (
              <TableRow key={risk.id}>
                <TableCell>{productLabel(risk.product)}</TableCell>
                <TableCell>{locationLabel(risk.location)}</TableCell>
                <TableCell align="right">{formatDecimal(risk.score, 1)}</TableCell>
                <TableCell>{risk.explanation}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </Panel>
  )
}

function PendingOrdersPanel({ panel }: { panel: Summary['pending_purchase_orders'] }) {
  return (
    <Panel
      title="Órdenes de compra pendientes"
      kind={panel.kind}
      subtitle={`${formatInteger(panel.total)} órdenes pendientes o aprobadas`}
      action={
        <Button component={RouterLink} to="/purchases?status=pending" size="small">
          Ver todas
        </Button>
      }
    >
      {panel.results.length === 0 ? (
        <EmptyState message="No hay órdenes de compra pendientes." />
      ) : (
        <Table size="small" aria-label="Órdenes de compra pendientes">
          <TableHead>
            <TableRow>
              <TableCell>Orden</TableCell>
              <TableCell>Fecha</TableCell>
              <TableCell>Proveedor</TableCell>
              <TableCell>Estado</TableCell>
              <TableCell align="right">Total</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {panel.results.map((order) => (
              <TableRow key={order.id}>
                <TableCell>{order.id}</TableCell>
                <TableCell>{formatDate(order.order_date)}</TableCell>
                <TableCell>{order.vendor.name}</TableCell>
                <TableCell>{order.status_label}</TableCell>
                <TableCell align="right">{formatDecimal(order.total)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </Panel>
  )
}

/** Panel principal: KPIs, alertas de caducidad, riesgo alto y órdenes pendientes. */
export function DashboardSummary() {
  const summary = useQuery({ queryKey: dashboardKeys.summary, queryFn: getDashboardSummary })

  if (summary.isPending) {
    return <LoadingState label="Cargando indicadores" />
  }
  if (summary.isError) {
    return <ErrorState error={summary.error} onRetry={() => void summary.refetch()} />
  }

  const data = summary.data
  return (
    <Stack spacing={3}>
      <Box
        sx={{
          display: 'grid',
          gap: 2,
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', lg: 'repeat(4, 1fr)' },
        }}
      >
        {data.kpis.map((kpi) => (
          <KpiCard key={kpi.key} kpi={kpi} />
        ))}
      </Box>
      <Typography variant="caption" color="text.secondary">
        Existencias y órdenes provienen de AdventureWorks (datos históricos); las fechas de
        caducidad se comparan con el {formatDate(`${data.reference_date}T00:00:00Z`)}.
      </Typography>
      <Box
        sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'repeat(2, 1fr)' } }}
      >
        <ExpiryAlertsPanel panel={data.expiry_alerts} />
        <HighRiskPanel panel={data.high_risk} />
      </Box>
      <PendingOrdersPanel panel={data.pending_purchase_orders} />
    </Stack>
  )
}
