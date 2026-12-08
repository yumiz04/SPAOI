import AddIcon from '@mui/icons-material/Add'
import HistoryIcon from '@mui/icons-material/History'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemText from '@mui/material/ListItemText'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import type { ConversationSummary } from './types'

interface ConversationPanelProps {
  conversations: ConversationSummary[]
  activeId: string | null
  isLoading: boolean
  isUnavailable: boolean
  error: string | null
  onSelect: (id: string) => void
  onNew: () => void
  onRetry: () => void
}

function formatDate(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  return new Intl.DateTimeFormat('es-ES', { dateStyle: 'short', timeStyle: 'short' }).format(date)
}

export function ConversationPanel({
  conversations,
  activeId,
  isLoading,
  isUnavailable,
  error,
  onSelect,
  onNew,
  onRetry,
}: ConversationPanelProps) {
  return (
    <Paper
      variant="outlined"
      component="aside"
      aria-label="Historial de conversaciones"
      sx={{
        p: 2,
        display: 'flex',
        flexDirection: 'column',
        height: { xs: 'auto', md: '100%' },
        maxHeight: { xs: 360, md: 'none' },
      }}
    >
      <Stack
        direction="row"
        sx={{ mb: 1, alignItems: 'center', justifyContent: 'space-between' }}
      >
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
          <HistoryIcon fontSize="small" />
          <Typography variant="h6">Historial</Typography>
        </Stack>
        <Button size="small" startIcon={<AddIcon />} onClick={onNew}>
          Nueva
        </Button>
      </Stack>

      <Typography variant="caption" color="text.secondary" sx={{ mb: 1 }}>
        Conversaciones del usuario
      </Typography>

      <Box sx={{ overflowY: 'auto', flexGrow: 1 }}>
        {isLoading && (
          <Stack sx={{ py: 2, alignItems: 'center' }}>
            <CircularProgress size={24} aria-label="Cargando historial" />
          </Stack>
        )}

        {!isLoading && isUnavailable && (
          <Alert severity="info">
            El historial guardado todavía no está disponible. Las conversaciones de esta sesión
            aparecerán aquí.
          </Alert>
        )}

        {!isLoading && !isUnavailable && error && (
          <Alert
            severity="error"
            action={
              <Button color="inherit" size="small" onClick={onRetry}>
                Reintentar
              </Button>
            }
          >
            {error}
          </Alert>
        )}

        {!isLoading && !isUnavailable && !error && conversations.length === 0 && (
          <Typography variant="body2" color="text.secondary" sx={{ py: 1 }}>
            Todavía no hay conversaciones.
          </Typography>
        )}

        {conversations.length > 0 && (
          <List dense disablePadding aria-label="Conversaciones">
            {conversations.map((conversation) => (
              <ListItemButton
                key={conversation.id}
                selected={conversation.id === activeId}
                onClick={() => onSelect(conversation.id)}
                sx={{ borderRadius: 1, alignItems: 'flex-start', mb: 0.5 }}
              >
                <ListItemText
                  primary={conversation.title || 'Conversación sin título'}
                  secondary={formatDate(conversation.created_at)}
                  slotProps={{
                    primary: { variant: 'body2', noWrap: true },
                    secondary: { variant: 'caption' },
                  }}
                />
              </ListItemButton>
            ))}
          </List>
        )}
      </Box>
    </Paper>
  )
}
