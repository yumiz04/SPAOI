import Box from '@mui/material/Box'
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
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { formatDate, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import { inventoryKeys, listInventory, listLocations } from './api'
import type { InventoryFilters } from './types'

/**
 * Existencias por ubicación. Sin ubicación seleccionada muestra todas las filas
 * con su ubicación; la selección vive en la URL (`?location=`).
 */
export function InventoryByLocation() {
  const { params, update: updateParams } = useUrlFilters()
  const filters: InventoryFilters = {
    productId: null,
    locationId: parsePositiveInt(params.get('location')),
    page: parsePositiveInt(params.get('page')) ?? 1,
    pageSize: normalizePageSize(parsePositiveInt(params.get('page_size'))),
  }

  const locations = useQuery({ queryKey: inventoryKeys.locations, queryFn: listLocations })
  const inventory = useQuery({
    queryKey: inventoryKeys.rows(filters),
    queryFn: () => listInventory(filters),
    placeholderData: keepPreviousData,
  })

  const selectedLocation = locations.data?.results.find(
    (location) => location.id === filters.locationId,
  )
  const showLocationColumn = filters.locationId === null

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <TextField
          select
          label="Ubicación"
          value={locations.data ? (filters.locationId ?? '') : ''}
          onChange={(event) => updateParams({ location: event.target.value || null })}
          size="small"
          sx={{ minWidth: 280 }}
          disabled={!locations.data}
          helperText={
            locations.isError
              ? 'No se pudieron cargar las ubicaciones; se muestran todas.'
              : locations.isPending
                ? 'Cargando ubicaciones…'
                : undefined
          }
        >
          <MenuItem value="">Todas las ubicaciones</MenuItem>
          {(locations.data?.results ?? []).map((location) => (
            <MenuItem key={location.id} value={location.id}>
              {location.name}
            </MenuItem>
          ))}
        </TextField>
      </Paper>

      {inventory.isPending ? (
        <LoadingState label="Cargando existencias" />
      ) : inventory.isError ? (
        <ErrorState error={inventory.error} onRetry={() => void inventory.refetch()} />
      ) : inventory.data.count === 0 ? (
        <EmptyState
          message={
            selectedLocation
              ? `No hay existencias registradas en ${selectedLocation.name}.`
              : 'No hay existencias registradas.'
          }
        />
      ) : (
        <Paper>
          {inventory.isFetching ? <LinearProgress aria-label="Actualizando existencias" /> : null}
          <Box
            sx={{ px: 2, pt: 2, display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}
          >
            <DataKindChip kind="historico" />
            <Typography variant="body2" color="text.secondary">
              {selectedLocation ? `${selectedLocation.name}: ` : ''}
              {formatInteger(inventory.data.count)}{' '}
              {inventory.data.count === 1 ? 'producto registrado' : 'productos registrados'}. Foto
              actual de AdventureWorks, sin histórico; se incluyen las filas con 0 unidades.
            </Typography>
          </Box>
          <TableContainer>
            <Table size="small" aria-label="Existencias">
              <TableHead>
                <TableRow>
                  <TableCell>Número</TableCell>
                  <TableCell>Producto</TableCell>
                  {showLocationColumn ? <TableCell>Ubicación</TableCell> : null}
                  <TableCell align="right">Cantidad</TableCell>
                  <TableCell>Estante</TableCell>
                  <TableCell align="right">Contenedor</TableCell>
                  <TableCell>Modificado</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {inventory.data.results.map((row) => (
                  <TableRow key={`${row.product.id}-${row.location.id}`} hover>
                    <TableCell sx={{ fontFamily: 'monospace' }}>
                      {row.product.product_number}
                    </TableCell>
                    <TableCell>
                      <Link component={RouterLink} to={`/products/${row.product.id}`}>
                        {row.product.name}
                      </Link>
                    </TableCell>
                    {showLocationColumn ? <TableCell>{row.location.name}</TableCell> : null}
                    <TableCell align="right" sx={{ fontWeight: 600 }}>
                      {formatInteger(row.quantity)}
                    </TableCell>
                    <TableCell>{row.shelf}</TableCell>
                    <TableCell align="right">{row.bin}</TableCell>
                    <TableCell>{formatDate(row.modified_date)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <PaginationBar
            count={inventory.data.count}
            page={filters.page}
            pageSize={filters.pageSize}
            onPageChange={(page) => updateParams({ page }, { resetPage: false })}
            onPageSizeChange={(pageSize) => updateParams({ page_size: pageSize })}
          />
        </Paper>
      )}
    </Stack>
  )
}
