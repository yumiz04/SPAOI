import Box from '@mui/material/Box'
import LinearProgress from '@mui/material/LinearProgress'
import Link from '@mui/material/Link'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Typography from '@mui/material/Typography'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link as RouterLink } from 'react-router-dom'
import { DataKindChip } from '../../components/DataKindChip'
import { PaginationBar } from '../../components/PaginationBar'
import { PeriodFields } from '../../components/PeriodFields'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { formatDecimal, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import { monthsBetween, validatePeriod } from '../../services/period'
import { ProductPicker } from '../catalog/ProductPicker'
import { getSalesTrend, listSales, salesKeys, type SalesPeriod } from './api'
import { SalesTrendChart } from './SalesTrendChart'

// Las ventas abarcan 2011-05-31 → 2014-06-30: por defecto, su último año completo.
const DEFAULT_SALES_PERIOD = { from: '2013-07-01', to: '2014-06-30' }

/** Tendencia mensual y ventas por producto en un periodo acotado. */
export function SalesOverview() {
  const { params, update } = useUrlFilters()
  const from = params.get('from') ?? DEFAULT_SALES_PERIOD.from
  const to = params.get('to') ?? DEFAULT_SALES_PERIOD.to
  const productId = parsePositiveInt(params.get('product'))
  const periodError = validatePeriod(from, to)
  const page = parsePositiveInt(params.get('page')) ?? 1
  const pageSize = normalizePageSize(parsePositiveInt(params.get('page_size')))
  const period: SalesPeriod = { dateFrom: from, dateTo: to, productId }
  const enabled = periodError === null

  const trend = useQuery({
    queryKey: salesKeys.trend(period),
    queryFn: () => getSalesTrend(period),
    enabled,
  })
  const sales = useQuery({
    queryKey: salesKeys.list(period, page, pageSize),
    queryFn: () => listSales(period, page, pageSize),
    enabled,
    placeholderData: keepPreviousData,
  })

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          <PeriodFields
            from={from}
            to={to}
            onChange={(next) => update(next)}
            error={periodError}
            hint="Histórico: 31/05/2011 – 30/06/2014"
          />
          <ProductPicker
            value={productId}
            onChange={(id) => update({ product: id })}
            label="Producto (opcional)"
          />
        </Stack>
      </Paper>

      {periodError ? (
        <EmptyState message={`Corrige el periodo para consultar: ${periodError}`} />
      ) : (
        <>
          <Paper sx={{ p: 2 }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 1 }}>
              <Typography component="h2" variant="h6">
                Tendencia de unidades vendidas
              </Typography>
              <DataKindChip kind="historico" />
            </Stack>
            {trend.isPending ? (
              <LoadingState label="Cargando tendencia" />
            ) : trend.isError ? (
              <ErrorState error={trend.error} onRetry={() => void trend.refetch()} />
            ) : trend.data.results.length === 0 ? (
              <EmptyState message="No hay ventas registradas en el periodo seleccionado." />
            ) : (
              <SalesTrendChart months={monthsBetween(from, to)} points={trend.data.results} />
            )}
          </Paper>

          <Paper>
            <Box sx={{ p: 2, pb: 1 }}>
              <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
                <Typography component="h2" variant="h6">
                  Ventas por producto
                </Typography>
                <DataKindChip kind="historico" />
              </Stack>
              <Typography variant="body2" color="text.secondary">
                Ordenadas por unidades. El importe suma las líneas en la moneda de cada pedido y no
                se convierte: no es comparable entre productos con pedidos en monedas distintas.
              </Typography>
            </Box>
            {sales.isPending ? (
              <LoadingState label="Cargando ventas" />
            ) : sales.isError ? (
              <Box sx={{ p: 2 }}>
                <ErrorState error={sales.error} onRetry={() => void sales.refetch()} />
              </Box>
            ) : sales.data.count === 0 ? (
              <Box sx={{ p: 2 }}>
                <EmptyState message="No hay ventas de productos en el periodo seleccionado." />
              </Box>
            ) : (
              <>
                {sales.isFetching ? <LinearProgress aria-label="Actualizando ventas" /> : null}
                <TableContainer>
                  <Table size="small" aria-label="Ventas por producto">
                    <TableHead>
                      <TableRow>
                        <TableCell>Número</TableCell>
                        <TableCell>Producto</TableCell>
                        <TableCell align="right">Unidades</TableCell>
                        <TableCell align="right">Pedidos</TableCell>
                        <TableCell align="right">Importe de líneas</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {sales.data.results.map((row) => (
                        <TableRow key={row.product.id} hover>
                          <TableCell sx={{ fontFamily: 'monospace' }}>
                            {row.product.product_number}
                          </TableCell>
                          <TableCell>
                            <Link component={RouterLink} to={`/products/${row.product.id}`}>
                              {row.product.name}
                            </Link>
                          </TableCell>
                          <TableCell align="right">{formatInteger(row.units_sold)}</TableCell>
                          <TableCell align="right">{formatInteger(row.orders)}</TableCell>
                          <TableCell align="right">{formatDecimal(row.line_amount)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
                <PaginationBar
                  count={sales.data.count}
                  page={page}
                  pageSize={pageSize}
                  onPageChange={(next) => update({ page: next }, { resetPage: false })}
                  onPageSizeChange={(next) => update({ page_size: next })}
                />
              </>
            )}
          </Paper>
        </>
      )}
    </Stack>
  )
}
