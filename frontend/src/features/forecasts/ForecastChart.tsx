import Box from '@mui/material/Box'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import ToggleButton from '@mui/material/ToggleButton'
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { useTheme } from '@mui/material/styles'
import { useId, useState } from 'react'
import { columnPath, niceScale } from '../../components/chartGeometry'
import { DataKindChip } from '../../components/DataKindChip'
import { formatDecimal, formatInteger, formatMonth } from '../../services/format'
import { type Forecast, METHOD_LABELS } from './api'

const WIDTH = 720
const HEIGHT = 280
const MARGIN = { top: 24, right: 12, bottom: 52, left: 56 }
const PLOT_W = WIDTH - MARGIN.left - MARGIN.right
const PLOT_H = HEIGHT - MARGIN.top - MARGIN.bottom
const FORECAST_KEY = 'pronostico'

function Swatch({ fill, dashed }: { fill: string; dashed?: string }) {
  return (
    <Box
      component="span"
      sx={{
        display: 'inline-block',
        width: 14,
        height: 14,
        borderRadius: '3px',
        bgcolor: fill,
        border: dashed ? `2px dashed ${dashed}` : 'none',
        verticalAlign: 'middle',
      }}
    />
  )
}

interface ForecastChartProps {
  forecast: Forecast
}

/**
 * Unidades vendidas por mes (histórico) y la demanda estimada para el horizonte
 * (pronóstico), que se distingue con textura, borde discontinuo y su etiqueta.
 */
export function ForecastChart({ forecast }: ForecastChartProps) {
  const theme = useTheme()
  const patternId = useId()
  const [view, setView] = useState<'chart' | 'table'>('chart')
  const [active, setActive] = useState<string | null>(null)
  const estimate = Number(forecast.estimated_demand)
  const horizonLabel = `Próx. ${formatInteger(forecast.horizon_days)} días`
  const history = forecast.history
  const used = new Set(forecast.months_used.map((month) => month.month))
  const { top, ticks } = niceScale(Math.max(estimate, ...history.map((point) => point.units)))
  const slots = history.length + 1
  const band = PLOT_W / slots
  const barWidth = Math.max(6, Math.min(40, band * 0.6))
  const y = (value: number) => MARGIN.top + PLOT_H - (value / top) * PLOT_H
  const historyColor = theme.palette.primary.main
  const forecastColor = theme.palette.warning.dark
  const usedIndexes = history.flatMap((point, index) => (used.has(point.month) ? [index] : []))
  const firstUsed = usedIndexes.length > 0 ? Math.min(...usedIndexes) : null
  const lastUsed = usedIndexes.length > 0 ? Math.max(...usedIndexes) : null
  const forecastLabel = `${horizonLabel}: ${formatDecimal(forecast.estimated_demand, 1)} unidades estimadas (pronóstico, ${METHOD_LABELS[forecast.method]})`

  return (
    <Box>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        spacing={2}
        sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' }, mb: 1 }}
      >
        <Stack direction="row" spacing={2} sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
          <Stack direction="row" spacing={0.75} sx={{ alignItems: 'center' }}>
            <Swatch fill={historyColor} />
            <Typography variant="body2">Ventas mensuales</Typography>
            <DataKindChip kind="historico" />
          </Stack>
          <Stack direction="row" spacing={0.75} sx={{ alignItems: 'center' }}>
            <Swatch fill="transparent" dashed={forecastColor} />
            <Typography variant="body2">Demanda estimada</Typography>
            <DataKindChip kind="pronostico" />
          </Stack>
        </Stack>
        <ToggleButtonGroup
          size="small"
          exclusive
          value={view}
          onChange={(_, next: 'chart' | 'table' | null) => next && setView(next)}
          aria-label="Vista del pronóstico"
        >
          <ToggleButton value="chart">Gráfica</ToggleButton>
          <ToggleButton value="table">Tabla</ToggleButton>
        </ToggleButtonGroup>
      </Stack>

      {view === 'chart' ? (
        <Box
          component="svg"
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label={`Ventas mensuales y pronóstico de demanda de ${forecast.product?.name ?? 'producto'}`}
          sx={{ width: '100%', height: 'auto', display: 'block', overflow: 'visible' }}
        >
          <defs>
            <pattern
              id={patternId}
              width={6}
              height={6}
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)"
            >
              <line x1={0} y1={0} x2={0} y2={6} stroke={forecastColor} strokeWidth={2} />
            </pattern>
          </defs>
          {ticks.map((tick) => (
            <g key={tick}>
              <line
                x1={MARGIN.left}
                x2={WIDTH - MARGIN.right}
                y1={y(tick)}
                y2={y(tick)}
                stroke={theme.palette.divider}
                strokeWidth={tick === 0 ? 1.5 : 1}
              />
              <text
                x={MARGIN.left - 8}
                y={y(tick)}
                textAnchor="end"
                dominantBaseline="middle"
                fontSize={11}
                fill={theme.palette.text.secondary}
              >
                {formatInteger(tick)}
              </text>
            </g>
          ))}

          {history.map((point, index) => {
            const center = MARGIN.left + band * index + band / 2
            const barTop = y(point.units)
            const label = `${formatMonth(point.month)}: ${formatInteger(point.units)} unidades vendidas${used.has(point.month) ? ' (usado en el cálculo)' : ''}`
            return (
              <g key={point.month}>
                {point.units > 0 ? (
                  <path
                    d={columnPath(center - barWidth / 2, barTop, barWidth, y(0) - barTop)}
                    fill={historyColor}
                    opacity={active === null || active === point.month ? 1 : 0.55}
                  />
                ) : null}
                <text
                  x={center}
                  y={HEIGHT - MARGIN.bottom + 16}
                  textAnchor="middle"
                  fontSize={11}
                  fill={theme.palette.text.secondary}
                >
                  {formatMonth(point.month)}
                </text>
                <Tooltip title={label} placement="top" arrow>
                  <rect
                    x={MARGIN.left + band * index}
                    y={MARGIN.top}
                    width={band}
                    height={PLOT_H}
                    fill="transparent"
                    tabIndex={0}
                    aria-label={label}
                    onPointerEnter={() => setActive(point.month)}
                    onPointerLeave={() => setActive(null)}
                    onFocus={() => setActive(point.month)}
                    onBlur={() => setActive(null)}
                    style={{ outline: 'none' }}
                  />
                </Tooltip>
              </g>
            )
          })}

          {firstUsed !== null && lastUsed !== null ? (
            <g>
              <line
                x1={MARGIN.left + band * firstUsed + 4}
                x2={MARGIN.left + band * (lastUsed + 1) - 4}
                y1={HEIGHT - MARGIN.bottom + 28}
                y2={HEIGHT - MARGIN.bottom + 28}
                stroke={theme.palette.text.secondary}
                strokeWidth={2}
              />
              <text
                x={MARGIN.left + (band * (firstUsed + lastUsed + 1)) / 2}
                y={HEIGHT - MARGIN.bottom + 42}
                textAnchor="middle"
                fontSize={11}
                fill={theme.palette.text.secondary}
              >
                Meses usados
              </text>
            </g>
          ) : null}

          {(() => {
            const index = history.length
            const center = MARGIN.left + band * index + band / 2
            const barTop = y(estimate)
            const height = y(0) - barTop
            return (
              <g>
                <line
                  x1={MARGIN.left + band * index}
                  x2={MARGIN.left + band * index}
                  y1={MARGIN.top}
                  y2={y(0)}
                  stroke={theme.palette.divider}
                  strokeDasharray="4 4"
                />
                {estimate > 0 ? (
                  <path
                    d={columnPath(center - barWidth / 2, barTop, barWidth, height)}
                    fill={`url(#${patternId})`}
                    stroke={forecastColor}
                    strokeWidth={2}
                    strokeDasharray="5 3"
                    opacity={active === null || active === FORECAST_KEY ? 1 : 0.55}
                  />
                ) : null}
                <text
                  x={center}
                  y={barTop - 6}
                  textAnchor="middle"
                  fontSize={11}
                  fontWeight={600}
                  fill={theme.palette.text.primary}
                >
                  ≈{formatDecimal(forecast.estimated_demand, 0)}
                </text>
                <text
                  x={center}
                  y={HEIGHT - MARGIN.bottom + 16}
                  textAnchor="middle"
                  fontSize={11}
                  fontWeight={600}
                  fill={theme.palette.text.primary}
                >
                  {horizonLabel}
                </text>
                <Tooltip title={forecastLabel} placement="top" arrow>
                  <rect
                    x={MARGIN.left + band * index}
                    y={MARGIN.top}
                    width={band}
                    height={PLOT_H}
                    fill="transparent"
                    tabIndex={0}
                    aria-label={forecastLabel}
                    onPointerEnter={() => setActive(FORECAST_KEY)}
                    onPointerLeave={() => setActive(null)}
                    onFocus={() => setActive(FORECAST_KEY)}
                    onBlur={() => setActive(null)}
                    style={{ outline: 'none' }}
                  />
                </Tooltip>
              </g>
            )
          })()}
        </Box>
      ) : (
        <Table size="small" aria-label="Ventas mensuales y pronóstico">
          <TableHead>
            <TableRow>
              <TableCell>Periodo</TableCell>
              <TableCell>Tipo</TableCell>
              <TableCell align="right">Unidades</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {history.map((point) => (
              <TableRow key={point.month}>
                <TableCell>
                  {formatMonth(point.month)}
                  {used.has(point.month) ? ' · usado en el cálculo' : ''}
                </TableCell>
                <TableCell>
                  <DataKindChip kind="historico" />
                </TableCell>
                <TableCell align="right">{formatInteger(point.units)}</TableCell>
              </TableRow>
            ))}
            <TableRow>
              <TableCell sx={{ fontWeight: 600 }}>{horizonLabel}</TableCell>
              <TableCell>
                <DataKindChip kind="pronostico" />
              </TableCell>
              <TableCell align="right" sx={{ fontWeight: 600 }}>
                ≈{formatDecimal(forecast.estimated_demand, 1)}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      )}
      <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 1 }}>
        Las columnas históricas son meses calendario; la de pronóstico cubre los próximos{' '}
        {formatInteger(forecast.horizon_days)} días desde la fecha de corte. Un mes sin columna no
        tuvo ventas del producto.
      </Typography>
    </Box>
  )
}
