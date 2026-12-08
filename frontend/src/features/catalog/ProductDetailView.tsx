import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link as RouterLink, useLocation } from 'react-router-dom'
import { DataKindChip } from '../../components/DataKindChip'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { ApiError } from '../../services/apiClient'
import { formatDate, formatInteger, formatMoney } from '../../services/format'
import { StockByLocation } from '../inventory/StockByLocation'
import { catalogKeys, getProduct } from './api'
import type { ProductDetail } from './types'

interface ProductDetailViewProps {
  productId: number
}

/** Ficha de un producto con sus existencias por ubicación en barras. */
export function ProductDetailView({ productId }: ProductDetailViewProps) {
  const product = useQuery({
    queryKey: catalogKeys.product(productId),
    queryFn: () => getProduct(productId),
  })

  if (product.isPending) {
    return <LoadingState label="Cargando producto" />
  }
  if (product.isError) {
    if (product.error instanceof ApiError && product.error.status === 404) {
      return (
        <Stack spacing={2}>
          <BackToCatalog />
          <EmptyState message={`No existe un producto con el identificador ${productId}.`} />
        </Stack>
      )
    }
    return <ErrorState error={product.error} onRetry={() => void product.refetch()} />
  }

  return <ProductSheet product={product.data} />
}

function BackToCatalog() {
  // Conserva búsqueda, filtros y página si se llegó desde la tabla.
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from ?? '/products'
  return (
    <Box>
      <Button component={RouterLink} to={from} startIcon={<ArrowBackIcon />} size="small">
        Volver a productos
      </Button>
    </Box>
  )
}

function ProductSheet({ product }: { product: ProductDetail }) {
  const category = product.category?.name ?? 'Sin categoría'
  const subcategory = product.subcategory?.name

  return (
    <Stack spacing={2}>
      <BackToCatalog />
      <Box>
        <Typography component="h1" variant="h4">
          {product.name}
        </Typography>
        <Stack
          direction="row"
          spacing={1}
          useFlexGap
          sx={{ mt: 1, flexWrap: 'wrap', alignItems: 'center' }}
        >
          <Chip label={product.product_number} size="small" sx={{ fontFamily: 'monospace' }} />
          <Chip label={subcategory ? `${category} / ${subcategory}` : category} size="small" />
          {product.is_discontinued ? (
            <Chip label="Fuera de catálogo" size="small" />
          ) : (
            <Chip label="En catálogo" size="small" color="success" variant="outlined" />
          )}
        </Stack>
      </Box>

      <Box
        sx={{
          display: 'grid',
          gap: 2,
          gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1fr) minmax(0, 1fr)' },
          alignItems: 'start',
        }}
      >
        <Paper sx={{ p: 2 }}>
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 2 }}>
            <Typography component="h2" variant="h6">
              Datos del producto
            </Typography>
            <DataKindChip kind="historico" />
          </Stack>
          <Box
            component="dl"
            sx={{ display: 'grid', gridTemplateColumns: 'auto 1fr', columnGap: 2, rowGap: 1, m: 0 }}
          >
            <Field label="Precio de lista">{formatMoney(product.list_price)}</Field>
            <Field label="Costo estándar">{formatMoney(product.standard_cost)}</Field>
            <Field label="Color">{product.color ?? '—'}</Field>
            <Field label="Talla">
              {product.size
                ? `${product.size}${product.size_unit_measure ? ` ${product.size_unit_measure.code}` : ''}`
                : '—'}
            </Field>
            <Field label="Peso">
              {product.weight
                ? `${product.weight}${product.weight_unit_measure ? ` ${product.weight_unit_measure.code}` : ''}`
                : '—'}
            </Field>
            <Field label="Stock de seguridad">{formatInteger(product.safety_stock_level)}</Field>
            <Field label="Punto de reorden">{formatInteger(product.reorder_point)}</Field>
            <Field label="Días de fabricación">{formatInteger(product.days_to_manufacture)}</Field>
            <Field label="Venta desde">{formatDate(product.sell_start_date)}</Field>
            <Field label="Venta hasta">{formatDate(product.sell_end_date)}</Field>
          </Box>
        </Paper>

        <StockByLocation productId={product.id} />
      </Box>
    </Stack>
  )
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <>
      <Typography component="dt" variant="body2" color="text.secondary">
        {label}
      </Typography>
      <Typography component="dd" variant="body2" sx={{ m: 0 }}>
        {children}
      </Typography>
    </>
  )
}
