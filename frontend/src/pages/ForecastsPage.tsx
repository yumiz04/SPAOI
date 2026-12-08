import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { ForecastView } from '../features/forecasts/ForecastView'

export function ForecastsPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Pronósticos
      </Typography>
      <ForecastView />
    </Box>
  )
}
