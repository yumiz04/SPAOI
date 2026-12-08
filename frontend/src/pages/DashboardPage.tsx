import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useAuth } from '../features/auth/context'

export function DashboardPage() {
  const { user } = useAuth()

  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Dashboard
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 3 }}>
        Bienvenido, {user?.full_name || user?.username}.
      </Typography>

      <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap', mb: 3 }}>
        {user?.roles.length ? (
          user.roles.map((role) => <Chip key={role} label={role} size="small" />)
        ) : (
          <Chip label="sin rol" size="small" />
        )}
      </Stack>

      <Alert severity="info">
        Las métricas de inventario, riesgo y alertas se habilitarán en las historias H12–H14.
      </Alert>

      <Card sx={{ mt: 3 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Tu sesión
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Usuario: {user?.username} · Correo: {user?.email || 'sin correo'}
          </Typography>
        </CardContent>
      </Card>
    </Box>
  )
}
