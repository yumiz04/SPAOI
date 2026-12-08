import Box from '@mui/material/Box'
import LinearProgress from '@mui/material/LinearProgress'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { DataKindChip } from '../../components/DataKindChip'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { formatDate, formatInteger } from '../../services/format'
import { inventoryKeys, listInventory } from './api'
import type { InventoryFilters, InventoryRow } from './types'

interface StockByLocationProps {
  productId: number
}

/**
 * Existencias de un producto por ubicación en barras horizontales. Cada barra
 * es proporcional a la ubicación con más unidades del producto.
 */
export function StockByLocation({ productId }: StockByLocationProps) {
  // Un producto está en pocas ubicaciones (AdventureWorks tiene 14): una página
  // de 100 trae todas sus filas.
  const filters: InventoryFilters = { productId, locationId: null, page: 1, pageSize: 100 }
  const inventory = useQuery({
    queryKey: inventoryKeys.rows(filters),
    queryFn: () => listInventory(filters),
  })

  return (
    <Paper sx={{ p: 2 }}>
      <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 2 }}>
        <Typography component="h2" variant="h6">
          Existencias por ubicación
        </Typography>
      </Stack>

      {inventory.isPending ? (
        <LoadingState label="Cargando existencias" />
      ) : inventory.isError ? (
        <ErrorState error={inventory.error} onRetry={() => void inventory.refetch()} />
      ) : inventory.data.results.length === 0 ? (
        <EmptyState message="AdventureWorks no tiene existencias registradas para este producto en ninguna ubicación (no equivale a stock cero)." />
      ) : (
        <StockBars rows={inventory.data.results} />
      )}
    </Paper>
  )
}

function StockBars({ rows }: { rows: InventoryRow[] }) {
  const { max, total } = barData(rows)
  return (
    <Stack spacing={2}>
      <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap' }} useFlexGap>
        <Typography variant="body2" color="text.secondary">
          Total en {rows.length} {rows.length === 1 ? 'ubicación' : 'ubicaciones'}:
        </Typography>
        <Typography variant="subtitle1" sx={{ fontWeight: 700 }} data-testid="stock-total">
          {formatInteger(total)} unidades
        </Typography>
        <DataKindChip kind="calculo" />
      </Stack>

      <Stack
        component="ul"
        spacing={1.5}
        sx={{ listStyle: 'none', m: 0, p: 0 }}
        aria-label="Existencias por ubicación"
      >
        {rows.map((row) => (
          <Box component="li" key={row.location.id}>
            <Stack direction="row" sx={{ justifyContent: 'space-between', mb: 0.5 }}>
              <Typography variant="body2">{row.location.name}</Typography>
              <Typography variant="body2" sx={{ fontWeight: 600 }}>
                {formatInteger(row.quantity)}
              </Typography>
            </Stack>
            <LinearProgress
              variant="determinate"
              value={max === 0 ? 0 : Math.round((row.quantity / max) * 100)}
              aria-label={`${row.location.name}: ${row.quantity} unidades`}
              sx={{ height: 10, borderRadius: 5 }}
            />
            <Typography variant="caption" color="text.secondary">
              Estante {row.shelf} · contenedor {row.bin} · modificado{' '}
              {formatDate(row.modified_date)}
            </Typography>
          </Box>
        ))}
      </Stack>

      <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
        <DataKindChip kind="historico" />
        <Typography variant="caption" color="text.secondary">
          Cantidades de la foto actual de AdventureWorks, sin fecha de corte ni histórico.
        </Typography>
      </Stack>
    </Stack>
  )
}

function barData(rows: InventoryRow[]) {
  return {
    max: Math.max(0, ...rows.map((row) => row.quantity)),
    total: rows.reduce((sum, row) => sum + row.quantity, 0),
  }
}
