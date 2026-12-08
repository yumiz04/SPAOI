import SearchIcon from '@mui/icons-material/Search'
import StarIcon from '@mui/icons-material/Star'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import InputAdornment from '@mui/material/InputAdornment'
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
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link as RouterLink } from 'react-router-dom'
import { DataKindChip } from '../../components/DataKindChip'
import { PaginationBar } from '../../components/PaginationBar'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useDebouncedValue } from '../../hooks/useDebouncedValue'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { formatDecimal, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import { listSuppliers, supplierKeys, type Supplier, type SupplierFilters } from './api'

const MAX_SEARCH_LENGTH = 100

function parseActive(value: string | null): boolean | null {
  return value === 'true' ? true : value === 'false' ? false : null
}

function declaredLeadTime(supplier: Supplier): string {
  if (supplier.average_lead_time_days === null) {
    return 'Sin productos enlazados'
  }
  const range =
    supplier.min_lead_time_days === supplier.max_lead_time_days
      ? ''
      : ` (${supplier.min_lead_time_days}–${supplier.max_lead_time_days})`
  return `${formatDecimal(supplier.average_lead_time_days, 1)} días${range}`
}

/** Proveedores con sus indicadores de entrega declarados e históricos. */
export function SupplierList() {
  const { params, update } = useUrlFilters()
  const search = params.get('search') ?? ''
  const filters: SupplierFilters = {
    search: useDebouncedValue(search),
    active: parseActive(params.get('active')),
    page: parsePositiveInt(params.get('page')) ?? 1,
    pageSize: normalizePageSize(parsePositiveInt(params.get('page_size'))),
  }

  const suppliers = useQuery({
    queryKey: supplierKeys.list(filters),
    queryFn: () => listSuppliers(filters),
    placeholderData: keepPreviousData,
  })

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          <TextField
            label="Buscar proveedor"
            value={search}
            onChange={(event) => update({ search: event.target.value.slice(0, MAX_SEARCH_LENGTH) })}
            size="small"
            sx={{ flex: 2 }}
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchIcon fontSize="small" />
                  </InputAdornment>
                ),
              },
            }}
          />
          <TextField
            select
            label="Vigencia"
            value={filters.active === null ? '' : String(filters.active)}
            onChange={(event) => update({ active: event.target.value || null })}
            size="small"
            sx={{ flex: 1, minWidth: 180 }}
          >
            <MenuItem value="">Todos</MenuItem>
            <MenuItem value="true">Activos</MenuItem>
            <MenuItem value="false">Inactivos</MenuItem>
          </TextField>
        </Stack>
      </Paper>

      {suppliers.isPending ? (
        <LoadingState label="Cargando proveedores" />
      ) : suppliers.isError ? (
        <ErrorState error={suppliers.error} onRetry={() => void suppliers.refetch()} />
      ) : suppliers.data.count === 0 ? (
        <EmptyState message="No se encontraron proveedores con esos filtros." />
      ) : (
        <Paper>
          {suppliers.isFetching ? <LinearProgress aria-label="Actualizando proveedores" /> : null}
          <Stack spacing={0.5} sx={{ px: 2, pt: 2 }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
              <DataKindChip kind="historico" />
              <Typography variant="body2" color="text.secondary">
                Lead time declarado: el que registra AdventureWorks por producto y proveedor.
              </Typography>
            </Stack>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
              <DataKindChip kind="calculo" />
              <Typography variant="body2" color="text.secondary">
                Lead time real: promedio de días entre orden y envío de sus compras. Casi todas las
                órdenes tardan 9 días, así que no sirve para comparar proveedores.
              </Typography>
            </Stack>
          </Stack>
          <TableContainer>
            <Table size="small" aria-label="Proveedores">
              <TableHead>
                <TableRow>
                  <TableCell>Proveedor</TableCell>
                  <TableCell>Cuenta</TableCell>
                  <TableCell align="right">Crédito</TableCell>
                  <TableCell>Vigencia</TableCell>
                  <TableCell align="right">Productos</TableCell>
                  <TableCell align="right">Lead time declarado</TableCell>
                  <TableCell align="right">Lead time real</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {suppliers.data.results.map((supplier) => (
                  <TableRow key={supplier.id} hover>
                    <TableCell>
                      <Stack direction="row" spacing={0.5} sx={{ alignItems: 'center' }}>
                        <Link
                          component={RouterLink}
                          to={`/purchases?vendor=${supplier.id}`}
                          aria-label={`Órdenes de compra de ${supplier.name}`}
                        >
                          {supplier.name}
                        </Link>
                        {supplier.preferred ? (
                          <StarIcon
                            fontSize="small"
                            color="action"
                            titleAccess="Proveedor preferente"
                          />
                        ) : null}
                      </Stack>
                    </TableCell>
                    <TableCell sx={{ fontFamily: 'monospace' }}>
                      {supplier.account_number}
                    </TableCell>
                    <TableCell align="right">{supplier.credit_rating}</TableCell>
                    <TableCell>
                      {supplier.active ? (
                        <Chip label="Activo" size="small" color="success" variant="outlined" />
                      ) : (
                        <Chip label="Inactivo" size="small" />
                      )}
                    </TableCell>
                    <TableCell align="right">{formatInteger(supplier.product_count)}</TableCell>
                    <TableCell align="right">{declaredLeadTime(supplier)}</TableCell>
                    <TableCell align="right">
                      {supplier.historical_average_lead_time_days === null
                        ? 'Sin órdenes'
                        : `${formatDecimal(supplier.historical_average_lead_time_days, 1)} días`}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <Box>
            <PaginationBar
              count={suppliers.data.count}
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
