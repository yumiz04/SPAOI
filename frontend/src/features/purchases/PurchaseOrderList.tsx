import CancelIcon from '@mui/icons-material/Cancel'
import CheckCircleIcon from '@mui/icons-material/CheckCircle'
import HourglassEmptyIcon from '@mui/icons-material/HourglassEmpty'
import ThumbUpIcon from '@mui/icons-material/ThumbUp'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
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
import type { ReactElement } from 'react'
import { DataKindChip } from '../../components/DataKindChip'
import { PaginationBar } from '../../components/PaginationBar'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { formatDate, formatDecimal, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import {
  listPurchaseOrders,
  purchaseKeys,
  type PurchaseFilters,
  type PurchaseStatus,
  type PurchaseStatusFilter,
} from './api'

const STATUS_CHIP: Record<
  PurchaseStatus,
  { icon: ReactElement; color: 'warning' | 'info' | 'error' | 'success' }
> = {
  1: { icon: <HourglassEmptyIcon />, color: 'warning' },
  2: { icon: <ThumbUpIcon />, color: 'info' },
  3: { icon: <CancelIcon />, color: 'error' },
  4: { icon: <CheckCircleIcon />, color: 'success' },
}

const STATUS_OPTIONS: { value: string; label: string }[] = [
  { value: '', label: 'Todos los estados' },
  { value: 'pending', label: 'Abiertas (pendientes y aprobadas)' },
  { value: '1', label: 'Pendiente' },
  { value: '2', label: 'Aprobada' },
  { value: '3', label: 'Rechazada' },
  { value: '4', label: 'Completa' },
]

function parseStatus(value: string | null): PurchaseStatusFilter {
  if (value === 'pending') {
    return 'pending'
  }
  return value && /^[1-4]$/.test(value) ? (Number(value) as PurchaseStatus) : null
}

/** Órdenes de compra con su estado; se pueden filtrar por estado y proveedor. */
export function PurchaseOrderList() {
  const { params, update } = useUrlFilters()
  const filters: PurchaseFilters = {
    status: parseStatus(params.get('status')),
    vendorId: parsePositiveInt(params.get('vendor')),
    page: parsePositiveInt(params.get('page')) ?? 1,
    pageSize: normalizePageSize(parsePositiveInt(params.get('page_size'))),
  }

  const orders = useQuery({
    queryKey: purchaseKeys.list(filters),
    queryFn: () => listPurchaseOrders(filters),
    placeholderData: keepPreviousData,
  })
  const vendorName =
    filters.vendorId !== null
      ? orders.data?.results.find((order) => order.vendor.id === filters.vendorId)?.vendor.name
      : undefined

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ alignItems: 'center' }}>
          <TextField
            select
            label="Estado"
            value={filters.status === null ? '' : String(filters.status)}
            onChange={(event) => update({ status: event.target.value || null })}
            size="small"
            sx={{ minWidth: 280 }}
          >
            {STATUS_OPTIONS.map((option) => (
              <MenuItem key={option.value} value={option.value}>
                {option.label}
              </MenuItem>
            ))}
          </TextField>
          {filters.vendorId !== null ? (
            <Chip
              label={`Proveedor: ${vendorName ?? `#${filters.vendorId}`}`}
              onDelete={() => update({ vendor: null })}
            />
          ) : null}
        </Stack>
      </Paper>

      {orders.isPending ? (
        <LoadingState label="Cargando órdenes de compra" />
      ) : orders.isError ? (
        <ErrorState error={orders.error} onRetry={() => void orders.refetch()} />
      ) : orders.data.count === 0 ? (
        <Stack spacing={1}>
          <EmptyState message="No hay órdenes de compra con esos filtros." />
          {filters.vendorId !== null ? (
            <Box>
              <Button size="small" onClick={() => update({ vendor: null })}>
                Quitar filtro de proveedor
              </Button>
            </Box>
          ) : null}
        </Stack>
      ) : (
        <Paper>
          {orders.isFetching ? <LinearProgress aria-label="Actualizando órdenes" /> : null}
          <Box
            sx={{ px: 2, pt: 2, display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}
          >
            <DataKindChip kind="historico" />
            <Typography variant="body2" color="text.secondary">
              {formatInteger(orders.data.count)} órdenes. El total es subtotal + impuesto + flete.
            </Typography>
          </Box>
          <TableContainer>
            <Table size="small" aria-label="Órdenes de compra">
              <TableHead>
                <TableRow>
                  <TableCell>Orden</TableCell>
                  <TableCell>Fecha</TableCell>
                  <TableCell>Envío</TableCell>
                  <TableCell>Proveedor</TableCell>
                  <TableCell>Estado</TableCell>
                  <TableCell align="right">Unidades pedidas</TableCell>
                  <TableCell align="right">Unidades recibidas</TableCell>
                  <TableCell align="right">Total</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {orders.data.results.map((order) => {
                  const chip = STATUS_CHIP[order.status]
                  return (
                    <TableRow key={order.id} hover>
                      <TableCell sx={{ fontFamily: 'monospace' }}>{order.id}</TableCell>
                      <TableCell>{formatDate(order.order_date)}</TableCell>
                      <TableCell>{formatDate(order.ship_date)}</TableCell>
                      <TableCell>{order.vendor.name}</TableCell>
                      <TableCell>
                        <Chip
                          icon={chip?.icon}
                          color={chip?.color ?? 'default'}
                          label={order.status_label}
                          size="small"
                          variant="outlined"
                        />
                      </TableCell>
                      <TableCell align="right">{formatInteger(order.units_ordered)}</TableCell>
                      <TableCell align="right">{formatInteger(order.units_received)}</TableCell>
                      <TableCell align="right">{formatDecimal(order.total)}</TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </TableContainer>
          <PaginationBar
            count={orders.data.count}
            page={filters.page}
            pageSize={filters.pageSize}
            onPageChange={(next) => update({ page: next }, { resetPage: false })}
            onPageSizeChange={(next) => update({ page_size: next })}
          />
        </Paper>
      )}
    </Stack>
  )
}
