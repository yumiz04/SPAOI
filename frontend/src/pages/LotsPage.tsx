import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { LotList } from '../features/lots/LotList'

export function LotsPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Lotes
      </Typography>
      <LotList />
    </Box>
  )
}
