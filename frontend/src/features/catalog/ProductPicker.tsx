import Autocomplete from '@mui/material/Autocomplete'
import TextField from '@mui/material/TextField'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useDebouncedValue } from '../../hooks/useDebouncedValue'
import { catalogKeys, getProduct, listProducts } from './api'

interface ProductOption {
  id: number
  product_number: string
  name: string
}

interface ProductPickerProps {
  value: number | null
  onChange: (productId: number | null) => void
  label?: string
  helperText?: string
  required?: boolean
}

/**
 * Selector de producto con búsqueda en el servidor (`/api/products/?search=`).
 * El valor es el `id`; si llega desde la URL se consulta su detalle para
 * mostrar el nombre.
 */
export function ProductPicker({
  value,
  onChange,
  label = 'Producto',
  helperText,
  required,
}: ProductPickerProps) {
  const [input, setInput] = useState('')
  const search = useDebouncedValue(input.trim())

  const selected = useQuery({
    queryKey: catalogKeys.product(value ?? 0),
    queryFn: () => getProduct(value as number),
    enabled: value !== null,
  })
  const filters = { search, categoryId: null, subcategoryId: null, page: 1, pageSize: 20 }
  const options = useQuery({
    queryKey: catalogKeys.products(filters),
    queryFn: () => listProducts(filters),
  })

  const selectedOption: ProductOption | null =
    value !== null && selected.data
      ? {
          id: selected.data.id,
          product_number: selected.data.product_number,
          name: selected.data.name,
        }
      : null

  return (
    <Autocomplete<ProductOption>
      value={selectedOption}
      onChange={(_, option) => onChange(option?.id ?? null)}
      inputValue={input}
      onInputChange={(_, next) => setInput(next)}
      options={options.data?.results ?? []}
      filterOptions={(items) => items}
      getOptionLabel={(option) => `${option.product_number} · ${option.name}`}
      isOptionEqualToValue={(option, current) => option.id === current.id}
      loading={options.isFetching || (value !== null && selected.isPending)}
      loadingText="Buscando productos…"
      noOptionsText={
        options.isError ? 'No se pudieron cargar los productos.' : 'Sin productos que coincidan.'
      }
      sx={{ minWidth: 300, flex: 2 }}
      renderInput={(params) => (
        <TextField
          {...params}
          label={label}
          size="small"
          required={required}
          helperText={helperText}
        />
      )}
    />
  )
}
