import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center', p: 3 }}>
      <Box sx={{ textAlign: 'center' }}>
        <Typography component="h1" variant="h3" gutterBottom>
          404
        </Typography>
        <Typography color="text.secondary" sx={{ mb: 3 }}>
          La página que buscas no existe.
        </Typography>
        <Button component={RouterLink} to="/dashboard" variant="contained">
          Ir al dashboard
        </Button>
      </Box>
    </Box>
  )
}
