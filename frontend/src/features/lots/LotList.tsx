import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutlined'
import EventBusyIcon from '@mui/icons-material/EventBusy'
import HelpOutlineIcon from '@mui/icons-material/HelpOutlined'
import WarningAmberIcon from '@mui/icons-material/WarningAmber'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import LinearProgress from '@mui/material/LinearProgress'
import Link from '@mui/material/Link'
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
import { alpha } from '@mui/material/styles'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import type { ReactElement } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { DataKindChip } from '../../components/DataKindChip'
import { PaginationBar } from '../../components/PaginationBar'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { formatDate, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import { LocationSelect } from '../inventory/LocationSelect'
import { type ExpiryStatus, type Lot, type LotFilters, listLots, lotKeys } from './api'

const STATUS: Record<
  ExpiryStatus,
  { label: string; icon: ReactElement; color: 'error' | 'warning' | 'success' | 'default' }
> = {
  caducado: { label: 'Caducado', icon: <EventBusyIcon />, color: 'error' },
  proximo: { label: 'Caduca pronto', icon: <WarningAmberIcon />, color: 'warning' },
  vigente: { label: 'Vigente', icon: <CheckCircleOutlineIcon />, color: 'success' },
  sin_caducidad: { label: 'Sin caducidad registrada', icon: <HelpOutlineIcon />, color: 'default' },
}

const STATUS_FILTERS: { value: ExpiryStatus | ''; label: string }[] = [
  { value: '', label: 'Todos' },
  { value: 'proximo', label: 'Caducan pronto' },
  { value: 'caducado', label: 'Caducados' },
  { value: 'vigente', label: 'Vigentes' },
  { value: 'sin_caducidad', label: 'Sin caducidad registrada' },
]

function parseExpiryStatus(value: string | null): ExpiryStatus | null {
  return value && value in STATUS ? (value as ExpiryStatus) : null
}

function daysText(lot: Lot): string {
  const days = lot.days_to_expiry
  if (days === null) {
    return '—'
  }
  if (days === 0) {
    return 'Hoy'
  }
  if (days < 0) {
    return `Hace ${formatInteger(-days)} ${days === -1 ? 'día' : 'días'}`
  }
  return `En ${formatInteger(days)} ${days === 1 ? 'día' : 'días'}`
}

/** Lotes ordenados por caducidad; los próximos a caducar y los caducados se resaltan. */
export function LotList() {
  const { params, update } = useUrlFilters()
  const filters: LotFilters = {
    expiryStatus: parseExpiryStatus(params.get('status')),
    locationId: parsePositiveInt(params.get('location')),
    page: parsePositiveInt(params.get('page')) ?? 1,
    pageSize: normalizePageSize(parsePositiveInt(params.get('page_size'))),
  }

  const lots = useQuery({
    queryKey: lotKeys.list(filters),
    queryFn: () => listLots(filters),
    placeholderData: keepPreviousData,
  })

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            select
            label="Caducidad"
            value={filters.expiryStatus ?? ''}
            onChange={(event) => update({ status: event.target.value || null })}
            size="small"
            sx={{ minWidth: 240 }}
          >
            {STATUS_FILTERS.map((option) => (
              <MenuItem key={option.value} value={option.value}>
                {option.label}
              </MenuItem>
            ))}
          </TextField>
          <LocationSelect
            value={filters.locationId}
            onChange={(locationId) => update({ location: locationId })}
          />
        </Stack>
      </Paper>

      {lots.isPending ? (
        <LoadingState label="Cargando lotes" />
      ) : lots.isError ? (
        <ErrorState error={lots.error} onRetry={() => void lots.refetch()} />
      ) : lots.data.count === 0 ? (
        <EmptyState
          message={
            filters.expiryStatus === null && filters.locationId === null
              ? 'Todavía no hay lotes registrados.'
              : 'No hay lotes con esos filtros.'
          }
        />
      ) : (
        <Paper>
          {lots.isFetching ? <LinearProgress aria-label="Actualizando lotes" /> : null}
          <Stack spacing={0.5} sx={{ px: 2, pt: 2 }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
              <DataKindChip kind="historico" />
              <Typography variant="body2" color="text.secondary">
                Lotes registrados en el sistema; la cantidad es la restante del lote.
              </Typography>
            </Stack>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
              <DataKindChip kind="calculo" />
              <Typography variant="body2" color="text.secondary">
                Días y estado de caducidad, según el umbral configurado. Si no se registró la
                caducidad, no se infiere.
              </Typography>
            </Stack>
          </Stack>
          <TableContainer>
            <Table size="small" aria-label="Lotes">
              <TableHead>
                <TableRow>
                  <TableCell>Lote</TableCell>
                  <TableCell>Producto</TableCell>
                  <TableCell>Ubicación</TableCell>
                  <TableCell>Ingreso</TableCell>
                  <TableCell>Caducidad</TableCell>
                  <TableCell align="right">Cantidad</TableCell>
                  <TableCell>Vence</TableCell>
                  <TableCell>Estado</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {lots.data.results.map((lot) => {
                  const status = STATUS[lot.expiry_status]
                  const highlight =
                    lot.expiry_status === 'proximo' || lot.expiry_status === 'caducado'
                  return (
                    <TableRow
                      key={lot.id}
                      hover
                      data-expiry={lot.expiry_status}
                      sx={
                        highlight
                          ? (theme) => ({
                              bgcolor: alpha(
                                theme.palette[status.color as 'error' | 'warning'].main,
                                0.08,
                              ),
                              '& > td:first-of-type': {
                                boxShadow: `inset 4px 0 0 ${theme.palette[status.color as 'error' | 'warning'].main}`,
                              },
                            })
                          : undefined
                      }
                    >
                      <TableCell sx={{ fontFamily: 'monospace' }}>{lot.lot_code}</TableCell>
                      <TableCell>
                        {lot.product ? (
                          <Link component={RouterLink} to={`/products/${lot.product.id}`}>
                            {lot.product.name}
                          </Link>
                        ) : (
                          <Typography variant="body2" color="text.secondary">
                            No disponible en el catálogo
                          </Typography>
                        )}
                      </TableCell>
                      <TableCell>{lot.location?.name ?? 'No disponible'}</TableCell>
                      <TableCell>{formatDate(lot.received_at)}</TableCell>
                      <TableCell>
                        {lot.expires_at ? formatDate(lot.expires_at) : 'Sin registrar'}
                      </TableCell>
                      <TableCell align="right">{formatInteger(lot.quantity)}</TableCell>
                      <TableCell sx={{ fontWeight: highlight ? 600 : undefined }}>
                        {daysText(lot)}
                      </TableCell>
                      <TableCell>
                        <Chip
                          icon={status.icon}
                          label={status.label}
                          color={status.color}
                          size="small"
                          variant={highlight ? 'filled' : 'outlined'}
                        />
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </TableContainer>
          <Box>
            <PaginationBar
              count={lots.data.count}
              page={filters.page}
              pageSize={filters.pageSize}
              onPageChange={(next) => update({ page: next }, { resetPage: false })}
              onPageSizeChange={(next) => update({ page_size: next })}
            />
          </Box>
        </Paper>
      )}
    </Stack>
  )
}
