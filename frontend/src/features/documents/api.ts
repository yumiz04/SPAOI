import { apiFetch } from '../../services/apiClient'
import { type PaginatedResponse, toQueryString } from '../../services/types'

export type DocumentStatus = 'procesando' | 'indexado' | 'error'

/** Versión de un documento RAG (`GET /api/documents/`). */
export interface RagDocument {
  id: number
  name: string
  file_name: string
  file_type: 'txt' | 'md' | 'pdf'
  version: number
  status: DocumentStatus
  is_current: boolean
  size_bytes: number
  sha256: string
  embedding_provider: string
  chunk_count: number
  error: string
  uploaded_by: string | null
  uploaded_at: string
  indexed_at: string | null
}

export interface ChunkPreview {
  order: number
  page: number | null
  content: string
}

export interface RagDocumentDetail extends RagDocument {
  chunks_preview: ChunkPreview[]
}

export interface DocumentFilters {
  status: DocumentStatus | null
  onlyCurrent: boolean
  page: number
  pageSize: number
}

/** Formatos y tamaño que valida también el backend (`DOCUMENT_MAX_UPLOAD_MB`). */
export const ACCEPTED_EXTENSIONS = ['txt', 'md', 'pdf'] as const

export const documentKeys = {
  all: ['documents'] as const,
  list: (filters: DocumentFilters) => ['documents', 'list', filters] as const,
}

export function listDocuments(filters: DocumentFilters): Promise<PaginatedResponse<RagDocument>> {
  const query = toQueryString({
    status: filters.status,
    is_current: filters.onlyCurrent ? 'true' : null,
    page: filters.page,
    page_size: filters.pageSize,
  })
  return apiFetch<PaginatedResponse<RagDocument>>(`/api/documents/${query}`)
}

export function uploadDocument(file: File, name: string): Promise<RagDocumentDetail> {
  const form = new FormData()
  form.append('file', file)
  if (name.trim()) {
    form.append('name', name.trim())
  }
  return apiFetch<RagDocumentDetail>('/api/documents/', { method: 'POST', body: form })
}

export function reindexDocument(id: number): Promise<RagDocumentDetail> {
  return apiFetch<RagDocumentDetail>(`/api/documents/${id}/reindex/`, { method: 'POST' })
}
