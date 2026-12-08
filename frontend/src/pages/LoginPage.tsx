import Alert from '@mui/material/Alert'
import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Typography from '@mui/material/Typography'
import InventoryIcon from '@mui/icons-material/Inventory2'
import { LoginForm } from '../features/auth/LoginForm'
import { useAuth } from '../features/auth/context'

export function LoginPage() {
  const { bootstrapError } = useAuth()

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        p: 2,
        bgcolor: 'background.default',
      }}
    >
      <Card sx={{ width: '100%', maxWidth: 420 }}>
        <CardContent sx={{ p: { xs: 3, sm: 4 } }}>
          <Box
            sx={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              textAlign: 'center',
              mb: 3,
            }}
          >
            <Avatar sx={{ bgcolor: 'primary.main', width: 56, height: 56, mb: 1.5 }}>
              <InventoryIcon />
            </Avatar>
            <Typography component="h1" variant="h5" sx={{ fontWeight: 700 }}>
              SPAOI
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Sistema Inteligente de Gestión y Análisis de Inventarios
            </Typography>
          </Box>

          {bootstrapError && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              {bootstrapError}
            </Alert>
          )}

          <LoginForm />
        </CardContent>
      </Card>
    </Box>
  )
}
