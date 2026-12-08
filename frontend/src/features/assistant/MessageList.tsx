import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import CircularProgress from '@mui/material/CircularProgress'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import SmartToyIcon from '@mui/icons-material/SmartToy'
import { MessageBubble } from './MessageBubble'
import type { ChatMessage } from './types'

interface MessageListProps {
  messages: ChatMessage[]
  isSending: boolean
  isLoadingConversation: boolean
}

export function MessageList({ messages, isSending, isLoadingConversation }: MessageListProps) {
  if (isLoadingConversation) {
    return (
      <Stack spacing={1.5} sx={{ py: 6, alignItems: 'center' }}>
        <CircularProgress size={28} aria-label="Cargando conversación" />
        <Typography variant="body2" color="text.secondary">
          Cargando conversación…
        </Typography>
      </Stack>
    )
  }

  if (messages.length === 0) {
    return (
      <Stack
        spacing={1.5}
        sx={{ py: 6, px: 2, alignItems: 'center', textAlign: 'center' }}
      >
        <Avatar sx={{ bgcolor: 'primary.main', width: 48, height: 48 }}>
          <SmartToyIcon />
        </Avatar>
        <Typography variant="h6">¿En qué puedo ayudarte?</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 460 }}>
          Pregunta por existencias, movimientos, riesgos, pronósticos o políticas de inventario.
          Cada respuesta indica las herramientas y las fuentes que se usaron.
        </Typography>
      </Stack>
    )
  }

  return (
    <Stack
      spacing={2}
      role="log"
      aria-live="polite"
      aria-label="Conversación con el asistente"
    >
      {messages.map((message) => (
        <MessageBubble key={message.id} message={message} />
      ))}

      {isSending && (
        <Box sx={{ display: 'flex', justifyContent: 'flex-start' }}>
          <Stack
            direction="row"
            spacing={1.5}
            sx={{
              px: 2,
              py: 1.5,
              borderRadius: 2,
              bgcolor: 'background.paper',
              border: 1,
              borderColor: 'divider',
              alignItems: 'center',
            }}
          >
            <CircularProgress size={18} />
            <Typography variant="body2" color="text.secondary">
              El asistente está pensando…
            </Typography>
          </Stack>
        </Box>
      )}
    </Stack>
  )
}
