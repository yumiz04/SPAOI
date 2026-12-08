import ArrowDownwardIcon from '@mui/icons-material/ArrowDownward'
import ArrowUpwardIcon from '@mui/icons-material/ArrowUpward'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import LinearProgress from '@mui/material/LinearProgress'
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
import { DataKindChip } from '../../components/DataKindChip'
import { PaginationBar } from '../../components/PaginationBar'
import { PeriodFields } from '../../components/PeriodFields'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { formatDate, formatDecimal, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import { validatePeriod } from '../../services/period'
import { ProductPicker } from '../catalog/ProductPicker'
import { listMovements, movementKeys } from './api'

// El histórico de movimientos abarca 2013-07-31 → 2014-08-03: por defecto se
// muestra su último año completo (366 días, el máximo que admite la API).
const DEFAULT_MOVEMENT_PERIOD = { from: '2013-08-03', to: '2014-08-03' }

/** Historial de movimientos de un producto en un periodo acotado. */
export function MovementHistory() {
  const { params, update } = useUrlFilters()
  const productId = parsePositiveInt(params.get('product'))
  const from = params.get('from') ?? DEFAULT_MOVEMENT_PERIOD.from
  const to = params.get('to') ?? DEFAULT_MOVEMENT_PERIOD.to
  const periodError = validatePeriod(from, to)
  const page = parsePositiveInt(params.get('page')) ?? 1
  const pageSize = normalizePageSize(parsePositiveInt(params.get('page_size')))

  const filters = { productId: productId ?? 0, dateFrom: from, dateTo: to, page, pageSize }
  const movements = useQuery({
    queryKey: movementKeys.list(filters),
    queryFn: () => listMovements(filters),
    enabled: productId !== null && periodError === null,
    placeholderData: keepPreviousData,
  })

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          <ProductPicker value={productId} onChange={(id) => update({ product: id })} required />
          <PeriodFields
            from={from}
            to={to}
            onChange={(period) => update(period)}
            error={periodError}
            hint="Histórico: 31/07/2013 – 03/08/2014"
          />
        </Stack>
      </Paper>

      {productId === null ? (
        <EmptyState message="Selecciona un producto para consultar sus movimientos; el periodo es obligatorio y no puede superar 366 días." />
      ) : periodError ? (
        <EmptyState message={`Corrige el periodo para consultar: ${periodError}`} />
      ) : movements.isPending ? (
        <LoadingState label="Cargando movimientos" />
      ) : movements.isError ? (
        <ErrorState error={movements.error} onRetry={() => void movements.refetch()} />
      ) : movements.data.count === 0 ? (
        <EmptyState message="No hay movimientos de este producto en el periodo seleccionado." />
      ) : (
        <Paper>
          {movements.isFetching ? <LinearProgress aria-label="Actualizando movimientos" /> : null}
          <Box
            sx={{ px: 2, pt: 2, display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}
          >
            <DataKindChip kind="historico" />
            <Typography variant="body2" color="text.secondary">
              {formatInteger(movements.data.count)} movimientos. El origen no registra ubicación ni
              saldo, así que no se muestran ni se calculan.
            </Typography>
          </Box>
          <TableContainer>
            <Table size="small" aria-label="Movimientos">
              <TableHead>
                <TableRow>
                  <TableCell>Fecha</TableCell>
                  <TableCell>Tipo</TableCell>
                  <TableCell>Dirección</TableCell>
                  <TableCell align="right">Cantidad</TableCell>
                  <TableCell align="right">Costo unitario</TableCell>
                  <TableCell>Referencia</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {movements.data.results.map((movement) => (
                  <TableRow key={movement.id} hover>
                    <TableCell>{formatDate(movement.date)}</TableCell>
                    <TableCell>{movement.transaction_type_label}</TableCell>
                    <TableCell>
                      {movement.direction === 'entrada' ? (
                        <Chip
                          icon={<ArrowDownwardIcon />}
                          label="Entrada"
                          size="small"
                          variant="outlined"
                        />
                      ) : (
                        <Chip
                          icon={<ArrowUpwardIcon />}
                          label="Salida"
                          size="small"
                          variant="outlined"
                        />
                      )}
                    </TableCell>
                    <TableCell align="right">{formatInteger(movement.quantity)}</TableCell>
                    <TableCell align="right">{formatDecimal(movement.unit_cost)}</TableCell>
                    <TableCell sx={{ fontFamily: 'monospace' }}>
                      {movement.reference_order_id}-{movement.reference_order_line_id}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <PaginationBar
            count={movements.data.count}
            page={page}
            pageSize={pageSize}
            onPageChange={(next) => update({ page: next }, { resetPage: false })}
            onPageSizeChange={(next) => update({ page_size: next })}
          />
        </Paper>
      )}
    </Stack>
  )
}
