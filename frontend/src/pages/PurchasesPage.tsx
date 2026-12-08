import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { PurchaseOrderList } from '../features/purchases/PurchaseOrderList'

export function PurchasesPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Compras
      </Typography>
      <PurchaseOrderList />
    </Box>
  )
}
