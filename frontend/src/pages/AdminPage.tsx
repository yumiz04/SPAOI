import DescriptionIcon from '@mui/icons-material/Description'
import TuneIcon from '@mui/icons-material/Tune'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router-dom'

export function AdminPage() {
  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Administración
      </Typography>
      <Stack spacing={2} sx={{ maxWidth: 640 }}>
        <Card variant="outlined">
          <CardActionArea component={RouterLink} to="/admin/documents">
            <CardContent>
              <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
                <DescriptionIcon color="primary" />
                <Box>
                  <Typography variant="h6">Documentos RAG</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Carga, versiona y reindexa las políticas y manuales que consulta el asistente.
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </CardActionArea>
        </Card>
        <Card variant="outlined">
          <CardActionArea component={RouterLink} to="/admin/risk-parameters">
            <CardContent>
              <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
                <TuneIcon color="primary" />
                <Box>
                  <Typography variant="h6">Parámetros de riesgo</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Ajusta los umbrales de cobertura y variabilidad del riesgo de desabasto.
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </CardActionArea>
        </Card>
        <Alert severity="info">
          La administración de usuarios se habilitará en una historia posterior.
        </Alert>
      </Stack>
    </Box>
  )
}
