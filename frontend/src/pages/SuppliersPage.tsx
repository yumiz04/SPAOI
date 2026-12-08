import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { SupplierList } from '../features/suppliers/SupplierList'

export function SuppliersPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Proveedores
      </Typography>
      <SupplierList />
    </Box>
  )
}
