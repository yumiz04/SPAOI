import Box from '@mui/material/Box'
import Link from '@mui/material/Link'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router-dom'
import { DocumentList } from '../features/documents/DocumentList'
import { DocumentUploadForm } from '../features/documents/DocumentUploadForm'

export function DocumentsAdminPage() {
  return (
    <Box>
      <Link component={RouterLink} to="/admin" variant="body2">
        Administración
      </Link>
      <Typography component="h1" variant="h4" gutterBottom>
        Documentos RAG
      </Typography>
      <Stack spacing={3}>
        <DocumentUploadForm />
        <DocumentList />
      </Stack>
    </Box>
  )
}
