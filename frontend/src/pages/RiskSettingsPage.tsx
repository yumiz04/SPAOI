import Box from '@mui/material/Box'
import Link from '@mui/material/Link'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router-dom'
import { RiskThresholdsAdmin } from '../features/risks/RiskThresholdsAdmin'

export function RiskSettingsPage() {
  return (
    <Box>
      <Link component={RouterLink} to="/admin" variant="body2">
        Administración
      </Link>
      <Typography component="h1" variant="h4" gutterBottom>
        Parámetros de riesgo
      </Typography>
      <RiskThresholdsAdmin />
    </Box>
  )
}
