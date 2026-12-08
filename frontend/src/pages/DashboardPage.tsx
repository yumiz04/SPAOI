import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { useAuth } from '../features/auth/context'
import { DashboardSummary } from '../features/dashboard/DashboardSummary'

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
      <DashboardSummary />
    </Box>
  )
}
