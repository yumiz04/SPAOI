import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Paper from '@mui/material/Paper'
import Typography from '@mui/material/Typography'
import { Composer } from './Composer'
import { ConversationPanel } from './ConversationPanel'
import { MessageList } from './MessageList'
import { useAssistantChat } from './useAssistantChat'

export function AssistantChat() {
  const chat = useAssistantChat()
  const isBusy = chat.isSending || chat.isLoadingConversation

  return (
    <Box>
      <Typography component="h1" variant="h4" gutterBottom>
        Asistente
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 2 }}>
        Conversa con el asistente sobre inventario, ventas, riesgos y políticas. Las respuestas
        muestran las herramientas y fuentes usadas.
      </Typography>

      <Box
        sx={{
          display: 'flex',
          flexDirection: { xs: 'column', md: 'row' },
          gap: 2,
          alignItems: 'stretch',
        }}
      >
        <Paper
          variant="outlined"
          sx={{
            flexGrow: 1,
            minWidth: 0,
            display: 'flex',
            flexDirection: 'column',
            minHeight: { xs: 520, md: 'calc(100vh - 260px)' },
            maxHeight: { md: 'calc(100vh - 200px)' },
            overflow: 'hidden',
          }}
        >
          <Box
            sx={{
              px: 2,
              py: 1.5,
              borderBottom: 1,
              borderColor: 'divider',
              bgcolor: 'grey.50',
            }}
          >
            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
              {chat.activeTitle ?? 'Nueva conversación'}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Respuestas generadas a partir de los servicios del sistema
            </Typography>
          </Box>

          <Box sx={{ flexGrow: 1, overflowY: 'auto', p: 2, bgcolor: 'background.default' }}>
            <MessageList
              messages={chat.messages}
              isSending={chat.isSending}
              isLoadingConversation={chat.isLoadingConversation}
            />
          </Box>

          {chat.sendError && (
            <Alert severity="error" onClose={chat.clearSendError} sx={{ mx: 2, mt: 1 }}>
              {chat.sendError}
            </Alert>
          )}

          {chat.historyDetailError && (
            <Alert
              severity="warning"
              onClose={chat.clearHistoryDetailError}
              sx={{ mx: 2, mt: 1 }}
            >
              No se pudo cargar la conversación: {chat.historyDetailError}
            </Alert>
          )}

          <Composer
            draft={chat.draft}
            onChange={chat.setDraft}
            onSend={() => {
              void chat.send()
            }}
            isSending={chat.isSending}
            disabled={isBusy}
          />
        </Paper>

        <Box sx={{ width: { xs: '100%', md: 320 }, flexShrink: 0 }}>
          <ConversationPanel
            conversations={chat.conversations}
            activeId={chat.activeId}
            isLoading={chat.isHistoryLoading}
            isUnavailable={chat.historyUnavailable}
            error={chat.historyError}
            onSelect={(id) => {
              void chat.selectConversation(id)
            }}
            onNew={chat.startNewConversation}
            onRetry={chat.reloadHistory}
          />
        </Box>
      </Box>
    </Box>
  )
}
