import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { MovementHistory } from '../features/movements/MovementHistory'

export function MovementsPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Movimientos
      </Typography>
      <MovementHistory />
    </Box>
  )
}
