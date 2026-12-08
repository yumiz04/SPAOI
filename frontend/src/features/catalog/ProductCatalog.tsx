import SearchIcon from '@mui/icons-material/Search'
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
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link as RouterLink, useLocation } from 'react-router-dom'
import { DataKindChip } from '../../components/DataKindChip'
import { PaginationBar } from '../../components/PaginationBar'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useDebouncedValue } from '../../hooks/useDebouncedValue'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { formatMoney, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import { catalogKeys, listCategories, listProducts } from './api'
import type { ProductFilters } from './types'

const MAX_SEARCH_LENGTH = 100

/**
 * Tabla paginada del catálogo con búsqueda y filtros por categoría. Los filtros
 * viven en la URL para conservarlos al volver desde el detalle de un producto.
 */
export function ProductCatalog() {
  const { params, update: updateParams } = useUrlFilters()
  const location = useLocation()
  const search = params.get('search') ?? ''
  // La URL se actualiza en cada tecla; la petición espera a que el texto se estabilice.
  const debouncedSearch = useDebouncedValue(search)
  const filters: ProductFilters = {
    search: debouncedSearch,
    categoryId: parsePositiveInt(params.get('category')),
    subcategoryId: parsePositiveInt(params.get('subcategory')),
    page: parsePositiveInt(params.get('page')) ?? 1,
    pageSize: normalizePageSize(parsePositiveInt(params.get('page_size'))),
  }

  const categories = useQuery({ queryKey: catalogKeys.categories, queryFn: listCategories })
  const products = useQuery({
    queryKey: catalogKeys.products(filters),
    queryFn: () => listProducts(filters),
    placeholderData: keepPreviousData,
  })

  const subcategories = (categories.data?.results ?? [])
    .filter((category) => filters.categoryId === null || category.id === filters.categoryId)
    .flatMap((category) => category.subcategories)
    .sort((a, b) => a.name.localeCompare(b.name))

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          <TextField
            label="Buscar"
            placeholder="Nombre o número de producto"
            value={search}
            onChange={(event) =>
              updateParams({ search: event.target.value.slice(0, MAX_SEARCH_LENGTH) })
            }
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
            label="Categoría"
            value={filters.categoryId ?? ''}
            onChange={(event) =>
              updateParams({ category: event.target.value || null, subcategory: null })
            }
            size="small"
            sx={{ flex: 1, minWidth: 180 }}
            disabled={categories.isError}
            helperText={categories.isError ? 'No se pudieron cargar las categorías.' : undefined}
          >
            <MenuItem value="">Todas</MenuItem>
            {(categories.data?.results ?? []).map((category) => (
              <MenuItem key={category.id} value={category.id}>
                {category.name}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            select
            label="Subcategoría"
            value={filters.subcategoryId ?? ''}
            onChange={(event) => updateParams({ subcategory: event.target.value || null })}
            size="small"
            sx={{ flex: 1, minWidth: 180 }}
            disabled={categories.isError}
          >
            <MenuItem value="">Todas</MenuItem>
            {subcategories.map((subcategory) => (
              <MenuItem key={subcategory.id} value={subcategory.id}>
                {subcategory.name}
              </MenuItem>
            ))}
          </TextField>
        </Stack>
      </Paper>

      {products.isPending ? (
        <LoadingState label="Cargando productos" />
      ) : products.isError ? (
        <ErrorState error={products.error} onRetry={() => void products.refetch()} />
      ) : products.data.count === 0 ? (
        <EmptyState message="No se encontraron productos con esos filtros." />
      ) : (
        <Paper>
          {products.isFetching ? <LinearProgress aria-label="Actualizando productos" /> : null}
          <Box sx={{ px: 2, pt: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
            <DataKindChip kind="historico" />
            <Box component="span" sx={{ color: 'text.secondary', typography: 'body2' }}>
              Catálogo de AdventureWorks; incluye productos fuera de catálogo.
            </Box>
          </Box>
          <TableContainer>
            <Table size="small" aria-label="Productos">
              <TableHead>
                <TableRow>
                  <TableCell>Número</TableCell>
                  <TableCell>Nombre</TableCell>
                  <TableCell>Categoría</TableCell>
                  <TableCell>Color</TableCell>
                  <TableCell>Talla</TableCell>
                  <TableCell align="right">Precio de lista</TableCell>
                  <TableCell>Estado</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {products.data.results.map((product) => (
                  <TableRow key={product.id} hover>
                    <TableCell sx={{ fontFamily: 'monospace' }}>{product.product_number}</TableCell>
                    <TableCell>
                      <Link
                        component={RouterLink}
                        to={`/products/${product.id}`}
                        state={{ from: `${location.pathname}${location.search}` }}
                      >
                        {product.name}
                      </Link>
                    </TableCell>
                    <TableCell>
                      {product.category
                        ? `${product.category.name}${product.subcategory ? ` / ${product.subcategory.name}` : ''}`
                        : 'Sin categoría'}
                    </TableCell>
                    <TableCell>{product.color ?? '—'}</TableCell>
                    <TableCell>{product.size ?? '—'}</TableCell>
                    <TableCell align="right">{formatMoney(product.list_price)}</TableCell>
                    <TableCell>
                      {product.is_discontinued ? (
                        <Chip label="Fuera de catálogo" size="small" />
                      ) : (
                        <Chip label="En catálogo" size="small" color="success" variant="outlined" />
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <PaginationBar
            count={products.data.count}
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
