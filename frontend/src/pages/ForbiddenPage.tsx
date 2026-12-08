import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router-dom'

export function ForbiddenPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Acceso denegado
      </Typography>
      <Alert severity="warning" sx={{ mb: 2 }}>
        No tienes permiso para ver esta sección.
      </Alert>
      <Button component={RouterLink} to="/dashboard" variant="contained">
        Volver al dashboard
      </Button>
    </Box>
  )
}
