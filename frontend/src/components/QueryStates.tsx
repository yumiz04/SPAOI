import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import Typography from '@mui/material/Typography'
import { ApiError } from '../services/apiClient'

interface LoadingStateProps {
  label?: string
}

/** Indicador de carga para una sección de datos. */
export function LoadingState({ label = 'Cargando datos' }: LoadingStateProps) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 4, justifyContent: 'center' }}>
      <CircularProgress size={28} aria-label={label} />
      <Typography color="text.secondary">{label}…</Typography>
    </Box>
  )
}

interface ErrorStateProps {
  error: unknown
  onRetry?: () => void
}

/** Mensaje de error sin trazas: usa el `message` del envelope de la API. */
export function ErrorState({ error, onRetry }: ErrorStateProps) {
  const message =
    error instanceof ApiError ? error.message : 'No se pudieron cargar los datos. Intenta de nuevo.'
  return (
    <Alert
      severity="error"
      action={
        onRetry ? (
          <Button color="inherit" size="small" onClick={onRetry}>
            Reintentar
          </Button>
        ) : undefined
      }
    >
      {message}
    </Alert>
  )
}

interface EmptyStateProps {
  message: string
}

/** Estado vacío: la consulta respondió bien pero no hay resultados. */
export function EmptyState({ message }: EmptyStateProps) {
  return <Alert severity="info">{message}</Alert>
}
