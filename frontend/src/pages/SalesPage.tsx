import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { SalesOverview } from '../features/sales/SalesOverview'

export function SalesPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Ventas
      </Typography>
      <SalesOverview />
    </Box>
  )
}
