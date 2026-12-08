import UploadFileIcon from '@mui/icons-material/UploadFile'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useRef, useState } from 'react'
import { ApiError } from '../../services/apiClient'
import { formatInteger } from '../../services/format'
import { ACCEPTED_EXTENSIONS, type RagDocumentDetail, documentKeys, uploadDocument } from './api'

function extensionOf(fileName: string): string {
  const dot = fileName.lastIndexOf('.')
  return dot === -1 ? '' : fileName.slice(dot + 1).toLowerCase()
}

/** Mensaje del primer campo con error (`details.file`, `details.name`) o el general. */
function uploadErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return 'No se pudo cargar el documento. Intenta de nuevo.'
  }
  const details = error.details as Record<string, unknown> | null | undefined
  for (const field of ['file', 'name', 'non_field_errors']) {
    const value = details?.[field]
    if (Array.isArray(value) && typeof value[0] === 'string') {
      return value[0]
    }
  }
  return error.message
}

function UploadResult({ document }: { document: RagDocumentDetail }) {
  if (document.status !== 'indexado') {
    return (
      <Alert severity="warning">
        «{document.name}» v{document.version} se guardó pero no se indexó: {document.error} Puedes
        reindexarlo desde la lista cuando el proveedor de embeddings esté disponible.
      </Alert>
    )
  }
  return (
    <Alert severity="success">
      <Typography variant="body2">
        «{document.name}» v{document.version} indexado en {formatInteger(document.chunk_count)}{' '}
        {document.chunk_count === 1 ? 'fragmento' : 'fragmentos'} con el proveedor{' '}
        {document.embedding_provider}.
      </Typography>
      {document.chunks_preview.length > 0 ? (
        <Box component="ol" sx={{ m: 0, mt: 1, pl: 2.5 }} aria-label="Primeros fragmentos">
          {document.chunks_preview.map((chunk) => (
            <Typography component="li" variant="caption" key={chunk.order} sx={{ mb: 0.5 }}>
              {chunk.page !== null ? `Página ${chunk.page}: ` : ''}
              {chunk.content}
            </Typography>
          ))}
        </Box>
      ) : null}
    </Alert>
  )
}

/** Carga un archivo como nueva versión de un documento y lo indexa. */
export function DocumentUploadForm() {
  const queryClient = useQueryClient()
  const inputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [name, setName] = useState('')
  const [localError, setLocalError] = useState<string | null>(null)

  const upload = useMutation({
    mutationFn: ({ file, name }: { file: File; name: string }) => uploadDocument(file, name),
    onSuccess: () => {
      setFile(null)
      setName('')
      if (inputRef.current) {
        inputRef.current.value = ''
      }
      void queryClient.invalidateQueries({ queryKey: documentKeys.all })
    },
  })

  function selectFile(selected: File | null) {
    upload.reset()
    setLocalError(null)
    if (selected && !ACCEPTED_EXTENSIONS.includes(extensionOf(selected.name) as never)) {
      setFile(null)
      setLocalError(`Formato no admitido. Usa ${ACCEPTED_EXTENSIONS.join(', ')}.`)
      return
    }
    setFile(selected)
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!file) {
      setLocalError('Selecciona un archivo.')
      return
    }
    upload.mutate({ file, name })
  }

  return (
    <Paper component="form" onSubmit={submit} sx={{ p: 2 }} aria-label="Cargar documento">
      <Stack spacing={2}>
        <Box>
          <Typography component="h2" variant="h6">
            Cargar documento
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Políticas, procedimientos o manuales en {ACCEPTED_EXTENSIONS.join(', ')}. Si ya existe
            un documento con el mismo nombre se guarda como una versión nueva. Revisa la procedencia
            del documento antes de cargarlo: el asistente lo usará como fuente.
          </Typography>
        </Box>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ alignItems: 'center' }}>
          <Button
            variant="outlined"
            component="label"
            startIcon={<UploadFileIcon />}
            disabled={upload.isPending}
          >
            Seleccionar archivo
            <input
              ref={inputRef}
              hidden
              type="file"
              aria-label="Archivo"
              accept={ACCEPTED_EXTENSIONS.map((ext) => `.${ext}`).join(',')}
              onChange={(event) => selectFile(event.target.files?.[0] ?? null)}
            />
          </Button>
          <Typography variant="body2" color={file ? 'text.primary' : 'text.secondary'}>
            {file ? file.name : 'Ningún archivo seleccionado'}
          </Typography>
        </Stack>
        <TextField
          label="Nombre del documento"
          helperText="Opcional: por defecto, el nombre del archivo."
          value={name}
          onChange={(event) => setName(event.target.value)}
          size="small"
          slotProps={{ htmlInput: { maxLength: 150 } }}
          disabled={upload.isPending}
        />
        {localError ? <Alert severity="error">{localError}</Alert> : null}
        {upload.isError ? <Alert severity="error">{uploadErrorMessage(upload.error)}</Alert> : null}
        {upload.isSuccess ? <UploadResult document={upload.data} /> : null}
        <Box>
          <Button type="submit" variant="contained" loading={upload.isPending} disabled={!file}>
            Cargar e indexar
          </Button>
        </Box>
      </Stack>
    </Paper>
  )
}
