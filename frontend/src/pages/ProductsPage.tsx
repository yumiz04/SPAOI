import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { ProductCatalog } from '../features/catalog/ProductCatalog'

export function ProductsPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Productos
      </Typography>
      <ProductCatalog />
    </Box>
  )
}
