import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { RiskList } from '../features/risks/RiskList'

export function RisksPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Riesgos
      </Typography>
      <RiskList />
    </Box>
  )
}
