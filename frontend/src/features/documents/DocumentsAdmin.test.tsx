import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it, vi } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'
import type { RagDocument, RagDocumentDetail } from './api'

const ADMIN = { roles: ['administrador'] }

const INDEXED: RagDocument = {
  id: 2,
  name: 'politica_caducidad',
  file_name: 'politica_caducidad.md',
  file_type: 'md',
  version: 2,
  status: 'indexado',
  is_current: true,
  size_bytes: 2048,
  sha256: 'a'.repeat(64),
  embedding_provider: 'local',
  chunk_count: 4,
  error: '',
  uploaded_by: 'admin',
  uploaded_at: '2026-12-08T10:00:00Z',
  indexed_at: '2026-12-08T10:00:02Z',
}

const FAILED: RagDocument = {
  ...INDEXED,
  id: 3,
  name: 'manual_recepcion',
  file_name: 'manual.pdf',
  file_type: 'pdf',
  version: 1,
  status: 'error',
  is_current: false,
  embedding_provider: '',
  chunk_count: 0,
  error: 'No se pudieron generar los embeddings: el proveedor no está disponible.',
  indexed_at: null,
}

function detail(document: RagDocument, preview = true): RagDocumentDetail {
  return {
    ...document,
    chunks_preview: preview ? [{ order: 1, page: null, content: '# Política de caducidad' }] : [],
  }
}

function mockList(documents: RagDocument[] = [INDEXED, FAILED]) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/documents/'), ({ request }) => {
      calls.push(new URL(request.url).searchParams)
      return HttpResponse.json(page(documents))
    }),
  )
  return calls
}

describe('administración de documentos RAG', () => {
  it('sólo el administrador ve la sección en Administración', async () => {
    authenticateAs(ADMIN)
    mockList()
    renderApp(['/admin'])

    await userEvent.click(await screen.findByRole('link', { name: /Documentos RAG/ }))

    expect(await screen.findByRole('heading', { name: 'Documentos RAG' })).toBeInTheDocument()
  })

  it('deniega la pantalla a un analista', async () => {
    authenticateAs()
    renderApp(['/admin/documents'])

    expect(await screen.findByText(/no tienes permiso/i)).toBeInTheDocument()
    expect(screen.queryByRole('table', { name: 'Documentos' })).not.toBeInTheDocument()
  })

  it('lista versiones con estado, vigencia y errores', async () => {
    authenticateAs(ADMIN)
    mockList()
    renderApp(['/admin/documents'])

    const table = await screen.findByRole('table', { name: 'Documentos' })
    const [indexed, failed] = within(table).getAllByRole('row').slice(1)
    expect(indexed).toHaveAttribute('data-status', 'indexado')
    expect(within(indexed).getByText('politica_caducidad')).toBeInTheDocument()
    expect(within(indexed).getByText('Vigente')).toBeInTheDocument()
    expect(within(indexed).getByText('v2')).toBeInTheDocument()
    expect(within(indexed).getByText('Indexado')).toBeInTheDocument()
    expect(within(indexed).getByText(/2 KB/)).toBeInTheDocument()
    expect(within(failed).getByText('Error')).toBeInTheDocument()
    expect(within(failed).queryByText('Vigente')).not.toBeInTheDocument()
    expect(within(failed).getByText(/proveedor no está disponible/)).toBeInTheDocument()
  })

  it('muestra el estado vacío y filtra por vigentes', async () => {
    authenticateAs(ADMIN)
    const calls = mockList([])
    renderApp(['/admin/documents'])

    expect(
      await screen.findByText('Todavía no se ha cargado ningún documento.'),
    ).toBeInTheDocument()
    await userEvent.click(screen.getByRole('switch', { name: 'Solo versiones vigentes' }))

    await waitFor(() => expect(calls.at(-1)?.get('is_current')).toBe('true'))
    expect(await screen.findByText('No hay documentos con esos filtros.')).toBeInTheDocument()
  })

  it('muestra el error de la API al listar', async () => {
    authenticateAs(ADMIN)
    server.use(
      http.get(api('/api/documents/'), () =>
        errorResponse('permission_denied', 'No tiene el rol requerido para esta acción.', 403),
      ),
    )
    renderApp(['/admin/documents'])

    expect(
      await screen.findByText('No tiene el rol requerido para esta acción.'),
    ).toBeInTheDocument()
  })

  it('carga un archivo con nombre y muestra el resultado de la indexación', async () => {
    authenticateAs(ADMIN)
    mockList()
    const fetchSpy = vi.spyOn(globalThis, 'fetch')
    server.use(
      http.post(api('/api/documents/'), () => HttpResponse.json(detail(INDEXED), { status: 201 })),
    )
    renderApp(['/admin/documents'])

    const form = await screen.findByRole('form', { name: 'Cargar documento' })
    const submit = within(form).getByRole('button', { name: 'Cargar e indexar' })
    expect(submit).toBeDisabled()
    await userEvent.upload(
      within(form).getByLabelText('Archivo'),
      new File(['# Política'], 'politica_caducidad.md', { type: 'text/markdown' }),
    )
    await userEvent.type(within(form).getByLabelText(/Nombre del documento/), 'Caducidad')
    await userEvent.click(submit)

    expect(await within(form).findByText(/v2 indexado en 4 fragmentos/)).toBeInTheDocument()
    expect(within(form).getByText('# Política de caducidad')).toBeInTheDocument()
    const upload = fetchSpy.mock.calls.find(([, init]) => init?.method === 'POST')
    const body = upload?.[1]?.body as FormData
    expect(body.get('name')).toBe('Caducidad')
    expect((body.get('file') as File).name).toBe('politica_caducidad.md')
    fetchSpy.mockRestore()
  })

  it('rechaza formatos no admitidos antes de enviar', async () => {
    authenticateAs(ADMIN)
    mockList()
    renderApp(['/admin/documents'])

    const form = await screen.findByRole('form', { name: 'Cargar documento' })
    await userEvent.upload(
      within(form).getByLabelText('Archivo'),
      new File(['x'], 'politica.docx'),
      { applyAccept: false },
    )

    expect(within(form).getByText(/Formato no admitido/)).toBeInTheDocument()
    expect(within(form).getByRole('button', { name: 'Cargar e indexar' })).toBeDisabled()
  })

  it('muestra el error de validación del backend', async () => {
    authenticateAs(ADMIN)
    mockList()
    server.use(
      http.post(api('/api/documents/'), () =>
        HttpResponse.json(
          {
            error: {
              code: 'validation_error',
              message: 'Datos inválidos.',
              details: { file: ['El archivo supera el tamaño máximo de 5 MB.'] },
            },
          },
          { status: 400 },
        ),
      ),
    )
    renderApp(['/admin/documents'])

    const form = await screen.findByRole('form', { name: 'Cargar documento' })
    await userEvent.upload(within(form).getByLabelText('Archivo'), new File(['x'], 'grande.pdf'))
    await userEvent.click(within(form).getByRole('button', { name: 'Cargar e indexar' }))

    expect(
      await within(form).findByText('El archivo supera el tamaño máximo de 5 MB.'),
    ).toBeInTheDocument()
  })

  it('avisa cuando el documento se guardó pero no se indexó', async () => {
    authenticateAs(ADMIN)
    mockList()
    server.use(
      http.post(api('/api/documents/'), () =>
        HttpResponse.json(detail(FAILED, false), { status: 201 }),
      ),
    )
    renderApp(['/admin/documents'])

    const form = await screen.findByRole('form', { name: 'Cargar documento' })
    await userEvent.upload(within(form).getByLabelText('Archivo'), new File(['x'], 'manual.pdf'))
    await userEvent.click(within(form).getByRole('button', { name: 'Cargar e indexar' }))

    expect(await within(form).findByText(/se guardó pero no se indexó/)).toBeInTheDocument()
  })

  it('reindexa un documento y refresca la lista', async () => {
    authenticateAs(ADMIN)
    const calls = mockList()
    let reindexed = 0
    server.use(
      http.post(api('/api/documents/3/reindex/'), () => {
        reindexed += 1
        return HttpResponse.json(detail({ ...FAILED, status: 'indexado', chunk_count: 1 }))
      }),
    )
    renderApp(['/admin/documents'])

    await userEvent.click(
      await screen.findByRole('button', { name: 'Reindexar manual_recepcion v1' }),
    )

    expect(await screen.findByText(/v1 reindexado en 1 fragmento\./)).toBeInTheDocument()
    expect(reindexed).toBe(1)
    await waitFor(() => expect(calls.length).toBeGreaterThan(1))
  })

  it('informa si el proveedor no está disponible al reindexar', async () => {
    authenticateAs(ADMIN)
    mockList()
    server.use(
      http.post(api('/api/documents/2/reindex/'), () =>
        errorResponse(
          'indexing_unavailable',
          'No se pudo reindexar: el proveedor de embeddings no está disponible.',
          503,
        ),
      ),
    )
    renderApp(['/admin/documents'])

    await userEvent.click(
      await screen.findByRole('button', { name: 'Reindexar politica_caducidad v2' }),
    )

    expect(await screen.findByText(/No se pudo reindexar/)).toBeInTheDocument()
  })
})
