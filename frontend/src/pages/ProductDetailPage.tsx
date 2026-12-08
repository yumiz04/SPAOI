import { useParams } from 'react-router-dom'
import { EmptyState } from '../components/QueryStates'
import { ProductDetailView } from '../features/catalog/ProductDetailView'
import { parsePositiveInt } from '../services/format'

export function ProductDetailPage() {
  const { productId } = useParams()
  const id = parsePositiveInt(productId ?? null)
  if (id === null) {
    return <EmptyState message="El identificador de producto no es válido." />
  }
  // `key` reinicia el estado al navegar entre productos.
  return <ProductDetailView key={id} productId={id} />
}
