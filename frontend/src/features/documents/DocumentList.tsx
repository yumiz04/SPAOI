import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutlined'
import ErrorOutlineIcon from '@mui/icons-material/ErrorOutlined'
import HourglassEmptyIcon from '@mui/icons-material/HourglassEmpty'
import RefreshIcon from '@mui/icons-material/Refresh'
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import FormControlLabel from '@mui/material/FormControlLabel'
import LinearProgress from '@mui/material/LinearProgress'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Switch from '@mui/material/Switch'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { ReactElement } from 'react'
import { PaginationBar } from '../../components/PaginationBar'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { ApiError } from '../../services/apiClient'
import { formatDate, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import {
  type DocumentFilters,
  type DocumentStatus,
  type RagDocument,
  documentKeys,
  listDocuments,
  reindexDocument,
} from './api'

const STATUS: Record<
  DocumentStatus,
  { label: string; icon: ReactElement; color: 'success' | 'error' | 'default' }
> = {
  indexado: { label: 'Indexado', icon: <CheckCircleOutlineIcon />, color: 'success' },
  error: { label: 'Error', icon: <ErrorOutlineIcon />, color: 'error' },
  procesando: { label: 'Procesando', icon: <HourglassEmptyIcon />, color: 'default' },
}

const STATUS_FILTERS: { value: DocumentStatus | ''; label: string }[] = [
  { value: '', label: 'Todos' },
  { value: 'indexado', label: 'Indexados' },
  { value: 'error', label: 'Con error' },
]

function parseStatus(value: string | null): DocumentStatus | null {
  return value && value in STATUS ? (value as DocumentStatus) : null
}

function formatSize(bytes: number): string {
  if (bytes < 1024) {
    return `${formatInteger(bytes)} B`
  }
  if (bytes < 1024 * 1024) {
    return `${formatInteger(Math.round(bytes / 1024))} KB`
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function reindexErrorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : 'No se pudo reindexar el documento.'
}

/** Versiones de documentos RAG con su estado de indexación y la acción de reindexar. */
export function DocumentList() {
  const queryClient = useQueryClient()
  const { params, update } = useUrlFilters()
  const filters: DocumentFilters = {
    status: parseStatus(params.get('status')),
    onlyCurrent: params.get('current') === '1',
    page: parsePositiveInt(params.get('page')) ?? 1,
    pageSize: normalizePageSize(parsePositiveInt(params.get('page_size'))),
  }

  const documents = useQuery({
    queryKey: documentKeys.list(filters),
    queryFn: () => listDocuments(filters),
    placeholderData: keepPreviousData,
  })

  const reindex = useMutation({
    mutationFn: (document: RagDocument) => reindexDocument(document.id),
    onSettled: () => void queryClient.invalidateQueries({ queryKey: documentKeys.all }),
  })

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ alignItems: 'center' }}>
          <TextField
            select
            label="Estado"
            value={filters.status ?? ''}
            onChange={(event) => update({ status: event.target.value || null })}
            size="small"
            sx={{ minWidth: 200 }}
          >
            {STATUS_FILTERS.map((option) => (
              <MenuItem key={option.value} value={option.value}>
                {option.label}
              </MenuItem>
            ))}
          </TextField>
          <FormControlLabel
            control={
              <Switch
                checked={filters.onlyCurrent}
                onChange={(event) => update({ current: event.target.checked ? '1' : null })}
              />
            }
            label="Solo versiones vigentes"
          />
        </Stack>
      </Paper>

      {reindex.isError ? (
        <Alert severity="error" onClose={() => reindex.reset()}>
          {reindexErrorMessage(reindex.error)}
        </Alert>
      ) : null}
      {reindex.isSuccess ? (
        <Alert severity="success" onClose={() => reindex.reset()}>
          «{reindex.data.name}» v{reindex.data.version} reindexado en{' '}
          {formatInteger(reindex.data.chunk_count)}{' '}
          {reindex.data.chunk_count === 1 ? 'fragmento' : 'fragmentos'}.
        </Alert>
      ) : null}

      {documents.isPending ? (
        <LoadingState label="Cargando documentos" />
      ) : documents.isError ? (
        <ErrorState error={documents.error} onRetry={() => void documents.refetch()} />
      ) : documents.data.count === 0 ? (
        <EmptyState
          message={
            filters.status === null && !filters.onlyCurrent
              ? 'Todavía no se ha cargado ningún documento.'
              : 'No hay documentos con esos filtros.'
          }
        />
      ) : (
        <Paper>
          {documents.isFetching ? <LinearProgress aria-label="Actualizando documentos" /> : null}
          <TableContainer>
            <Table size="small" aria-label="Documentos">
              <TableHead>
                <TableRow>
                  <TableCell>Documento</TableCell>
                  <TableCell align="right">Versión</TableCell>
                  <TableCell>Estado</TableCell>
                  <TableCell align="right">Fragmentos</TableCell>
                  <TableCell>Embeddings</TableCell>
                  <TableCell>Carga</TableCell>
                  <TableCell>Indexación</TableCell>
                  <TableCell align="right">Acciones</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {documents.data.results.map((document) => {
                  const status = STATUS[document.status]
                  const running = reindex.isPending && reindex.variables?.id === document.id
                  return (
                    <TableRow key={document.id} hover data-status={document.status}>
                      <TableCell>
                        <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
                          <Typography variant="body2" sx={{ fontWeight: 600 }}>
                            {document.name}
                          </Typography>
                          {document.is_current ? (
                            <Chip label="Vigente" size="small" color="primary" variant="outlined" />
                          ) : null}
                        </Stack>
                        <Typography variant="caption" color="text.secondary">
                          {document.file_name} · {document.file_type.toUpperCase()} ·{' '}
                          {formatSize(document.size_bytes)}
                        </Typography>
                      </TableCell>
                      <TableCell align="right">v{document.version}</TableCell>
                      <TableCell>
                        <Tooltip title={document.error || ''}>
                          <Chip
                            icon={status.icon}
                            label={status.label}
                            color={status.color}
                            size="small"
                            variant="outlined"
                          />
                        </Tooltip>
                        {document.error ? (
                          <Typography
                            variant="caption"
                            color="error"
                            sx={{ display: 'block', mt: 0.5 }}
                          >
                            {document.error}
                          </Typography>
                        ) : null}
                      </TableCell>
                      <TableCell align="right">{formatInteger(document.chunk_count)}</TableCell>
                      <TableCell>{document.embedding_provider || '—'}</TableCell>
                      <TableCell>
                        {formatDate(document.uploaded_at)}
                        <Typography
                          variant="caption"
                          color="text.secondary"
                          sx={{ display: 'block' }}
                        >
                          {document.uploaded_by ?? 'Usuario eliminado'}
                        </Typography>
                      </TableCell>
                      <TableCell>{formatDate(document.indexed_at)}</TableCell>
                      <TableCell align="right">
                        <Button
                          size="small"
                          startIcon={<RefreshIcon />}
                          loading={running}
                          disabled={reindex.isPending && !running}
                          onClick={() => reindex.mutate(document)}
                          aria-label={`Reindexar ${document.name} v${document.version}`}
                        >
                          Reindexar
                        </Button>
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </TableContainer>
          <PaginationBar
            count={documents.data.count}
            page={filters.page}
            pageSize={filters.pageSize}
            onPageChange={(page) => update({ page }, { resetPage: false })}
            onPageSizeChange={(pageSize) => update({ page_size: pageSize })}
          />
        </Paper>
      )}
    </Stack>
  )
}
