import type { KeyboardEvent } from 'react'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import SendIcon from '@mui/icons-material/Send'
import { MAX_MESSAGE_LENGTH } from './useAssistantChat'

interface ComposerProps {
  draft: string
  onChange: (value: string) => void
  onSend: () => void
  isSending: boolean
  disabled: boolean
}

export function Composer({ draft, onChange, onSend, isSending, disabled }: ComposerProps) {
  const canSend = draft.trim().length > 0 && !isSending && !disabled

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      if (canSend) {
        onSend()
      }
    }
  }

  return (
    <Box sx={{ p: 2, borderTop: 1, borderColor: 'divider', bgcolor: 'background.paper' }}>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        spacing={1.5}
        sx={{ alignItems: 'flex-end' }}
      >
        <TextField
          fullWidth
          multiline
          minRows={2}
          maxRows={6}
          label="Mensaje para el asistente"
          placeholder="Escribe tu pregunta…"
          value={draft}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isSending || disabled}
          slotProps={{ htmlInput: { maxLength: MAX_MESSAGE_LENGTH } }}
        />
        <Button
          variant="contained"
          startIcon={<SendIcon />}
          onClick={onSend}
          disabled={!canSend}
          sx={{ minWidth: 120 }}
        >
          Enviar
        </Button>
      </Stack>
      <Stack direction="row" sx={{ mt: 1, gap: 2, justifyContent: 'space-between' }}>
        <Typography variant="caption" color="text.secondary">
          Enter para enviar · Mayús+Enter para una línea nueva
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {draft.length}/{MAX_MESSAGE_LENGTH}
        </Typography>
      </Stack>
    </Box>
  )
}
