import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { InventoryByLocation } from '../features/inventory/InventoryByLocation'

export function InventoryPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Inventario
      </Typography>
      <InventoryByLocation />
    </Box>
  )
}
