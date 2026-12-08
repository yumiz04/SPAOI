import Box from '@mui/material/Box'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

interface AssistantMarkdownProps {
  content: string
}

/**
 * Renderiza la respuesta del agente como Markdown (listas, tablas, código).
 * `react-markdown` escapa el HTML por defecto: no se interpreta HTML recibido
 * en la respuesta, sólo se da formato al texto.
 */
export function AssistantMarkdown({ content }: AssistantMarkdownProps) {
  return (
    <Box
      sx={{
        typography: 'body2',
        '& > :first-of-type': { mt: 0 },
        '& > :last-child': { mb: 0 },
        '& p': { my: 1 },
        '& ul, & ol': { my: 1, pl: 3 },
        '& li': { my: 0.25 },
        '& h1, & h2, & h3, & h4': { mt: 2, mb: 1, lineHeight: 1.3 },
        '& h1': { fontSize: '1.25rem' },
        '& h2': { fontSize: '1.1rem' },
        '& h3': { fontSize: '1rem' },
        '& a': { color: 'primary.main' },
        '& code': {
          fontFamily: 'ui-monospace, SFMono-Regular, Consolas, monospace',
          fontSize: '0.85em',
          bgcolor: 'grey.200',
          px: 0.5,
          py: 0.1,
          borderRadius: 0.5,
        },
        '& pre': {
          bgcolor: 'grey.900',
          color: 'grey.50',
          p: 1.5,
          borderRadius: 1,
          overflowX: 'auto',
          '& code': { bgcolor: 'transparent', p: 0 },
        },
        '& blockquote': {
          borderLeft: 4,
          borderColor: 'divider',
          pl: 2,
          ml: 0,
          color: 'text.secondary',
        },
        '& table': {
          borderCollapse: 'collapse',
          width: '100%',
          my: 1.5,
          fontSize: '0.8125rem',
        },
        '& th, & td': {
          border: 1,
          borderColor: 'divider',
          px: 1,
          py: 0.5,
          textAlign: 'left',
          verticalAlign: 'top',
        },
        '& th': { bgcolor: 'grey.100', fontWeight: 600 },
        '& hr': { border: 0, borderTop: 1, borderColor: 'divider', my: 2 },
      }}
    >
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
    </Box>
  )
}
