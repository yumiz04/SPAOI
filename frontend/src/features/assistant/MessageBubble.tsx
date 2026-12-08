import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import Link from '@mui/material/Link'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import HandymanIcon from '@mui/icons-material/Handyman'
import { AssistantMarkdown } from './AssistantMarkdown'
import type { ChatMessage } from './types'

interface MessageBubbleProps {
  message: ChatMessage
}

function isExternalLink(source: string): boolean {
  return /^https?:\/\//i.test(source)
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user'

  return (
    <Box sx={{ display: 'flex', justifyContent: isUser ? 'flex-end' : 'flex-start' }}>
      <Paper
        elevation={0}
        sx={{
          maxWidth: { xs: '95%', sm: '85%' },
          px: 2,
          py: 1.5,
          borderRadius: 2,
          bgcolor: isUser ? 'primary.main' : 'background.paper',
          color: isUser ? 'primary.contrastText' : 'text.primary',
          border: isUser ? 0 : 1,
          borderColor: 'divider',
        }}
      >
        <Typography
          variant="caption"
          component="p"
          sx={{ fontWeight: 600, opacity: isUser ? 0.85 : 0.7, mb: 0.5 }}
        >
          {isUser ? 'Tú' : 'Asistente'}
        </Typography>

        {isUser ? (
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
            {message.content}
          </Typography>
        ) : (
          <AssistantMarkdown content={message.content} />
        )}

        {message.toolsUsed.length > 0 && (
          <Box sx={{ mt: 1.5 }}>
            <Typography variant="caption" color="text.secondary">
              Herramientas usadas
            </Typography>
            <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap', mt: 0.5 }}>
              {message.toolsUsed.map((tool) => (
                <Chip
                  key={tool}
                  size="small"
                  variant="outlined"
                  icon={<HandymanIcon />}
                  label={tool}
                />
              ))}
            </Stack>
          </Box>
        )}

        {message.sources.length > 0 && (
          <Box sx={{ mt: 1.5 }}>
            <Typography variant="caption" color="text.secondary">
              Fuentes
            </Typography>
            <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
              {message.sources.map((source) => (
                <Typography component="li" variant="body2" key={source} sx={{ mt: 0.25 }}>
                  {isExternalLink(source) ? (
                    <Link href={source} target="_blank" rel="noopener noreferrer">
                      {source}
                    </Link>
                  ) : (
                    source
                  )}
                </Typography>
              ))}
            </Box>
          </Box>
        )}
      </Paper>
    </Box>
  )
}
