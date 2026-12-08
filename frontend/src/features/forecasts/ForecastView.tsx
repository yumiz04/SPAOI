import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import LinearProgress from '@mui/material/LinearProgress'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { DataKindChip } from '../../components/DataKindChip'
import { PaginationBar } from '../../components/PaginationBar'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { formatDate, formatDecimal, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import { ProductPicker } from '../catalog/ProductPicker'
import {
  type ErrorMetrics,
  type Forecast,
  type ForecastFilters,
  type ForecastMethod,
  METHOD_LABELS,
  forecastKeys,
  listForecasts,
} from './api'
import { ForecastChart } from './ForecastChart'

const NOWRAP = { whiteSpace: 'nowrap' } as const

function parseMethod(value: string | null): ForecastMethod | null {
  return value && value in METHOD_LABELS ? (value as ForecastMethod) : null
}

function methodText(forecast: Pick<Forecast, 'method' | 'window'>): string {
  return forecast.method === 'promedio_movil' && forecast.window
    ? `Promedio móvil de ${forecast.window} ${forecast.window === 1 ? 'mes' : 'meses'}`
    : METHOD_LABELS[forecast.method]
}

function wape(metrics: ErrorMetrics | null | undefined): string {
  if (!metrics) {
    return '—'
  }
  return metrics.wape === null ? 'n/d' : `${formatDecimal(String(metrics.wape * 100), 1)} %`
}

function ForecastDetail({ forecast }: { forecast: Forecast }) {
  const evaluation = forecast.evaluation
  return (
    <Paper sx={{ p: 2 }}>
      <Stack spacing={2}>
        <Box>
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
            <Typography variant="h6" component="h2">
              {forecast.product?.name ?? 'Producto no disponible en el catálogo'}
            </Typography>
            <DataKindChip kind="pronostico" />
          </Stack>
          <Typography variant="body2" color="text.secondary">
            Estimación de {methodText(forecast).toLowerCase()} con ventas hasta el{' '}
            {formatDate(forecast.cutoff_date)}: ≈{formatDecimal(forecast.estimated_demand, 1)}{' '}
            unidades en los próximos {formatInteger(forecast.horizon_days)} días
            {forecast.daily_demand !== null
              ? ` (${formatDecimal(String(forecast.daily_demand), 2)} por día)`
              : ''}
            . Es una estimación exploratoria y puede no cumplirse.
          </Typography>
        </Box>

        <ForecastChart forecast={forecast} />

        <Box>
          <Typography variant="subtitle1" component="h3" gutterBottom>
            Error en meses reservados
          </Typography>
          {evaluation ? (
            <>
              <Typography variant="body2" color="text.secondary" gutterBottom>
                Se estimaron los meses {evaluation.start} a {evaluation.end} solo con los meses
                anteriores y se compararon con las ventas reales.
              </Typography>
              <Table size="small" aria-label="Error del pronóstico">
                <TableHead>
                  <TableRow>
                    <TableCell>Método</TableCell>
                    <TableCell align="right">MAE</TableCell>
                    <TableCell align="right">RMSE</TableCell>
                    <TableCell align="right">WAPE</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {[
                    { label: methodText(forecast), metrics: evaluation.method },
                    { label: 'Ingenuo (referencia)', metrics: evaluation.naive },
                  ].map(({ label, metrics }) => (
                    <TableRow key={label}>
                      <TableCell>{label}</TableCell>
                      <TableCell align="right">
                        {metrics ? formatDecimal(String(metrics.mae), 2) : '—'}
                      </TableCell>
                      <TableCell align="right">
                        {metrics ? formatDecimal(String(metrics.rmse), 2) : '—'}
                      </TableCell>
                      <TableCell align="right">{wape(metrics)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              {evaluation.beats_naive === false ? (
                <Alert severity="warning" sx={{ mt: 1 }}>
                  En esos meses, el pronóstico ingenuo tuvo menor error que este método.
                </Alert>
              ) : null}
            </>
          ) : (
            <Alert severity="info">
              No hay historial suficiente para reservar meses y medir el error: tómalo con
              precaución.
            </Alert>
          )}
        </Box>

        {forecast.notes.length > 0 ? (
          <Box>
            <Typography variant="subtitle1" component="h3">
              Notas del cálculo
            </Typography>
            <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
              {forecast.notes.map((note) => (
                <Typography component="li" variant="body2" key={note}>
                  {note}
                </Typography>
              ))}
            </Box>
          </Box>
        ) : null}
      </Stack>
    </Paper>
  )
}

/** Pronósticos de demanda guardados y la gráfica del que se selecciona. */
export function ForecastView() {
  const { params, update } = useUrlFilters()
  const filters: ForecastFilters = {
    productId: parsePositiveInt(params.get('product')),
    method: parseMethod(params.get('method')),
    page: parsePositiveInt(params.get('page')) ?? 1,
    pageSize: normalizePageSize(parsePositiveInt(params.get('page_size'))),
  }
  const selectedId = parsePositiveInt(params.get('selected'))

  const forecasts = useQuery({
    queryKey: forecastKeys.list(filters),
    queryFn: () => listForecasts(filters),
    placeholderData: keepPreviousData,
  })
  const rows = forecasts.data?.results ?? []
  const selected = rows.find((row) => row.id === selectedId) ?? rows[0] ?? null
  const hasFilters = filters.productId !== null || filters.method !== null

  return (
    <Stack spacing={2}>
      <Alert severity="warning" icon={false}>
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
          <DataKindChip kind="pronostico" />
          <Typography variant="body2">
            Los pronósticos son estimaciones exploratorias calculadas con ventas históricas de
            AdventureWorks (2011–2014). No son ventas reales ni decisiones de compra.
          </Typography>
        </Stack>
      </Alert>

      <Paper sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <Box sx={{ minWidth: 280 }}>
            <ProductPicker
              value={filters.productId}
              onChange={(productId) => update({ product: productId, selected: null })}
            />
          </Box>
          <TextField
            select
            label="Método"
            value={filters.method ?? ''}
            onChange={(event) => update({ method: event.target.value || null, selected: null })}
            size="small"
            sx={{ minWidth: 220 }}
          >
            <MenuItem value="">Todos los métodos</MenuItem>
            {(Object.keys(METHOD_LABELS) as ForecastMethod[]).map((method) => (
              <MenuItem key={method} value={method}>
                {METHOD_LABELS[method]}
              </MenuItem>
            ))}
          </TextField>
        </Stack>
      </Paper>

      {forecasts.isPending ? (
        <LoadingState label="Cargando pronósticos" />
      ) : forecasts.isError ? (
        <ErrorState error={forecasts.error} onRetry={() => void forecasts.refetch()} />
      ) : forecasts.data.count === 0 ? (
        <EmptyState
          message={
            hasFilters
              ? 'No hay pronósticos con esos filtros.'
              : 'Todavía no se han generado pronósticos de demanda.'
          }
        />
      ) : (
        <>
          <Paper>
            {forecasts.isFetching ? <LinearProgress aria-label="Actualizando pronósticos" /> : null}
            <TableContainer>
              <Table size="small" aria-label="Pronósticos de demanda">
                <TableHead>
                  <TableRow>
                    <TableCell>Producto</TableCell>
                    <TableCell>Método</TableCell>
                    <TableCell align="right">Demanda estimada</TableCell>
                    <TableCell align="right">Horizonte</TableCell>
                    <TableCell align="right">WAPE (método / ingenuo)</TableCell>
                    <TableCell>Corte</TableCell>
                    <TableCell>Gráfica</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {rows.map((forecast) => (
                    <TableRow key={forecast.id} hover selected={forecast.id === selected?.id}>
                      <TableCell>
                        {forecast.product?.name ?? 'No disponible en el catálogo'}
                      </TableCell>
                      <TableCell>{methodText(forecast)}</TableCell>
                      <TableCell align="right" sx={NOWRAP}>
                        ≈{formatDecimal(forecast.estimated_demand, 1)}
                      </TableCell>
                      <TableCell align="right" sx={NOWRAP}>
                        {formatInteger(forecast.horizon_days)} días
                      </TableCell>
                      <TableCell align="right" sx={NOWRAP}>
                        {forecast.evaluation
                          ? `${wape(forecast.evaluation.method)} / ${wape(forecast.evaluation.naive)}`
                          : 'Sin evaluación'}
                      </TableCell>
                      <TableCell sx={NOWRAP}>{formatDate(forecast.cutoff_date)}</TableCell>
                      <TableCell>
                        <Button
                          size="small"
                          sx={NOWRAP}
                          onClick={() => update({ selected: forecast.id }, { resetPage: false })}
                          aria-label={`Ver gráfica de ${forecast.product?.name ?? 'producto'} (${methodText(forecast)})`}
                        >
                          Ver gráfica
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
            <PaginationBar
              count={forecasts.data.count}
              page={filters.page}
              pageSize={filters.pageSize}
              onPageChange={(next) => update({ page: next, selected: null }, { resetPage: false })}
              onPageSizeChange={(next) => update({ page_size: next, selected: null })}
            />
          </Paper>
          {selected ? <ForecastDetail forecast={selected} /> : null}
        </>
      )}
    </Stack>
  )
}
