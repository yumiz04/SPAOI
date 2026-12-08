import Box from '@mui/material/Box'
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
import { useState } from 'react'
import { columnPath, niceScale } from '../../components/chartGeometry'
import { formatInteger, formatMonth } from '../../services/format'
import type { SalesTrendPoint } from './api'

const WIDTH = 720
const HEIGHT = 260
const MARGIN = { top: 24, right: 12, bottom: 32, left: 56 }
const PLOT_W = WIDTH - MARGIN.left - MARGIN.right
const PLOT_H = HEIGHT - MARGIN.top - MARGIN.bottom

interface SalesTrendChartProps {
  /** Todos los meses del periodo (`YYYY-MM`), tengan o no ventas. */
  months: string[]
  points: SalesTrendPoint[]
}

/**
 * Columnas de unidades vendidas por mes. Un mes sin ventas registradas no
 * tiene columna (no se dibuja un cero inventado) y la tabla lo indica.
 */
export function SalesTrendChart({ months, points }: SalesTrendChartProps) {
  const theme = useTheme()
  const [view, setView] = useState<'chart' | 'table'>('chart')
  const [active, setActive] = useState<string | null>(null)
  const byMonth = new Map(points.map((point) => [point.month, point]))
  const { top, ticks } = niceScale(Math.max(0, ...points.map((point) => point.units_sold)))
  const peak = points.reduce<SalesTrendPoint | null>(
    (best, point) => (best === null || point.units_sold > best.units_sold ? point : best),
    null,
  )
  const band = PLOT_W / Math.max(1, months.length)
  const barWidth = Math.max(4, Math.min(40, band * 0.6))
  const y = (value: number) => MARGIN.top + PLOT_H - (value / top) * PLOT_H

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'flex-end', mb: 1 }}>
        <ToggleButtonGroup
          size="small"
          exclusive
          value={view}
          onChange={(_, next: 'chart' | 'table' | null) => next && setView(next)}
          aria-label="Vista de la tendencia"
        >
          <ToggleButton value="chart">Gráfica</ToggleButton>
          <ToggleButton value="table">Tabla</ToggleButton>
        </ToggleButtonGroup>
      </Box>

      {view === 'chart' ? (
        <Box
          component="svg"
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label="Unidades vendidas por mes"
          sx={{ width: '100%', height: 'auto', display: 'block', overflow: 'visible' }}
        >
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

          {months.map((month, index) => {
            const point = byMonth.get(month)
            const center = MARGIN.left + band * index + band / 2
            const label = point
              ? `${formatMonth(month)}: ${formatInteger(point.units_sold)} unidades, ${formatInteger(point.orders)} pedidos`
              : `${formatMonth(month)}: sin ventas registradas`
            const barTop = point ? y(point.units_sold) : y(0)
            const isActive = active === month
            return (
              <g key={month}>
                {point && point.units_sold > 0 ? (
                  <path
                    d={columnPath(center - barWidth / 2, barTop, barWidth, y(0) - barTop)}
                    fill={theme.palette.primary.main}
                    opacity={active === null || isActive ? 1 : 0.55}
                  />
                ) : null}
                {point && peak?.month === month ? (
                  <text
                    x={center}
                    y={barTop - 6}
                    textAnchor="middle"
                    fontSize={11}
                    fontWeight={600}
                    fill={theme.palette.text.primary}
                  >
                    {formatInteger(point.units_sold)}
                  </text>
                ) : null}
                <text
                  x={center}
                  y={HEIGHT - MARGIN.bottom + 16}
                  textAnchor="middle"
                  fontSize={11}
                  fill={theme.palette.text.secondary}
                >
                  {formatMonth(month)}
                </text>
                <Tooltip title={label} placement="top" arrow>
                  {/* Área sensible de toda la franja del mes: mayor que la columna. */}
                  <rect
                    x={MARGIN.left + band * index}
                    y={MARGIN.top}
                    width={band}
                    height={PLOT_H}
                    fill="transparent"
                    tabIndex={0}
                    aria-label={label}
                    onPointerEnter={() => setActive(month)}
                    onPointerLeave={() => setActive(null)}
                    onFocus={() => setActive(month)}
                    onBlur={() => setActive(null)}
                    style={{ outline: 'none' }}
                  />
                </Tooltip>
              </g>
            )
          })}
        </Box>
      ) : (
        <Table size="small" aria-label="Unidades vendidas por mes">
          <TableHead>
            <TableRow>
              <TableCell>Mes</TableCell>
              <TableCell align="right">Unidades vendidas</TableCell>
              <TableCell align="right">Pedidos</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {months.map((month) => {
              const point = byMonth.get(month)
              return (
                <TableRow key={month}>
                  <TableCell>{formatMonth(month)}</TableCell>
                  {point ? (
                    <>
                      <TableCell align="right">{formatInteger(point.units_sold)}</TableCell>
                      <TableCell align="right">{formatInteger(point.orders)}</TableCell>
                    </>
                  ) : (
                    <TableCell align="right" colSpan={2}>
                      <Typography variant="body2" color="text.secondary">
                        Sin ventas registradas
                      </Typography>
                    </TableCell>
                  )}
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
      )}
    </Box>
  )
}
