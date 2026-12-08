import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { api, errorResponse, TEST_USER } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'
import type { ChatRequestPayload, ChatResponsePayload } from './types'

const CHAT_URL = api('/api/agent/chat/')
const CONVERSATIONS_URL = api('/api/agent/conversations/')
const CONVERSATION_ID = '8d5b7c1e-4f2a-4b7e-9a2c-0d1e2f3a4b5c'
const CREATED_AT = '2026-12-07T10:00:00Z'

const REPLY: ChatResponsePayload = {
  conversation_id: CONVERSATION_ID,
  answer: [
    'Se identificaron productos con riesgo alto:',
    '',
    '| Producto | Existencias |',
    '| --- | --- |',
    '| Bicicleta de montaña | 12 |',
    '',
    "Texto no confiable: <script>alert('xss')</script>",
  ].join('\n'),
  data: { items: [] },
  tools_used: ['consultar_existencias'],
  sources: ['Política de inventario'],
  created_at: CREATED_AT,
}

function mockSession() {
  server.use(
    http.get(api('/api/auth/me/'), () => HttpResponse.json(TEST_USER)),
    http.get(CONVERSATIONS_URL, () =>
      errorResponse('not_found', 'No existe el historial.', 404),
    ),
  )
}

async function sendMessage(
  user: ReturnType<typeof userEvent.setup>,
  text: string,
) {
  await user.type(await screen.findByLabelText('Mensaje para el asistente'), text)
  await user.click(screen.getByRole('button', { name: 'Enviar' }))
}

describe('interfaz del asistente', () => {
  it('muestra el estado vacío y avisa que el historial guardado no está disponible', async () => {
    mockSession()
    renderApp(['/assistant'])

    expect(await screen.findByRole('heading', { name: 'Asistente' })).toBeInTheDocument()
    expect(await screen.findByText('¿En qué puedo ayudarte?')).toBeInTheDocument()
    expect(
      await screen.findByText(/El historial guardado todavía no está disponible/),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled()
  })

  it('envía el mensaje y renderiza Markdown, herramientas y fuentes', async () => {
    mockSession()
    const requests: ChatRequestPayload[] = []
    server.use(
      http.post(CHAT_URL, async ({ request }) => {
        requests.push((await request.json()) as ChatRequestPayload)
        return HttpResponse.json(REPLY)
      }),
    )
    const user = userEvent.setup()
    renderApp(['/assistant'])

    await sendMessage(user, '¿Qué productos tienen riesgo?')

    expect(await screen.findByRole('table')).toBeInTheDocument()
    expect(screen.getByText('Bicicleta de montaña')).toBeInTheDocument()
    expect(screen.getByText('consultar_existencias')).toBeInTheDocument()
    expect(screen.getByText('Política de inventario')).toBeInTheDocument()
    expect(document.querySelector('script')).toBeNull()
    expect(requests[0]).toEqual({ conversation_id: null, message: '¿Qué productos tienen riesgo?' })

    const history = screen.getByRole('complementary', { name: 'Historial de conversaciones' })
    expect(within(history).getByText('¿Qué productos tienen riesgo?')).toBeInTheDocument()

    await sendMessage(user, '¿Y las ventas?')

    await waitFor(() => expect(requests).toHaveLength(2))
    expect(requests[1]).toEqual({
      conversation_id: CONVERSATION_ID,
      message: '¿Y las ventas?',
    })
  })

  it('muestra el indicador de carga mientras espera la respuesta', async () => {
    mockSession()
    let release: (() => void) | undefined
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    server.use(
      http.post(CHAT_URL, async () => {
        await gate
        return HttpResponse.json({ ...REPLY, answer: 'Respuesta tardía' })
      }),
    )
    const user = userEvent.setup()
    renderApp(['/assistant'])

    await sendMessage(user, 'Hola')

    expect(await screen.findByText('El asistente está pensando…')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled()

    release?.()

    expect(await screen.findByText('Respuesta tardía')).toBeInTheDocument()
    expect(screen.queryByText('El asistente está pensando…')).not.toBeInTheDocument()
  })

  it('muestra el error del agente y devuelve el texto para reintentar', async () => {
    mockSession()
    server.use(
      http.post(CHAT_URL, () =>
        errorResponse(
          'agent_unavailable',
          'El asistente no está disponible en este momento.',
          503,
        ),
      ),
    )
    const user = userEvent.setup()
    renderApp(['/assistant'])

    await sendMessage(user, 'Hola')

    expect(
      await screen.findByText('El asistente no está disponible en este momento.'),
    ).toBeInTheDocument()
    expect(screen.getByLabelText('Mensaje para el asistente')).toHaveValue('Hola')
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeEnabled()
  })

  it('lista las conversaciones y carga los mensajes guardados', async () => {
    const conversationId = '11111111-1111-4111-8111-111111111111'
    let detailCalls = 0
    server.use(
      http.get(api('/api/auth/me/'), () => HttpResponse.json(TEST_USER)),
      http.get(CONVERSATIONS_URL, () =>
        HttpResponse.json({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: conversationId,
              title: 'Riesgos de desabasto',
              created_at: '2026-12-01T09:30:00Z',
            },
          ],
        }),
      ),
      http.get(api(`/api/agent/conversations/${conversationId}/`), () => {
        detailCalls += 1
        return HttpResponse.json({
          id: conversationId,
          title: 'Riesgos de desabasto',
          created_at: '2026-12-01T09:30:00Z',
          messages: [
            {
              id: 1,
              role: 'user',
              content: '¿Qué productos tienen riesgo?',
              created_at: '2026-12-01T09:30:00Z',
            },
            {
              id: 2,
              role: 'assistant',
              content: 'Hay **3 productos** en riesgo.',
              created_at: '2026-12-01T09:31:00Z',
              tools_used: ['evaluar_riesgo_desabasto'],
              sources: [],
            },
          ],
        })
      }),
    )
    const user = userEvent.setup()
    renderApp(['/assistant'])

    const history = await screen.findByRole('complementary', {
      name: 'Historial de conversaciones',
    })
    const item = await within(history).findByRole('button', { name: /Riesgos de desabasto/ })
    await user.click(item)

    expect(await screen.findByText('3 productos')).toBeInTheDocument()
    expect(screen.getByText('evaluar_riesgo_desabasto')).toBeInTheDocument()
    expect(detailCalls).toBe(1)
  })

  it('muestra el error del historial y permite reintentar', async () => {
    server.use(
      http.get(api('/api/auth/me/'), () => HttpResponse.json(TEST_USER)),
      http.get(CONVERSATIONS_URL, () =>
        errorResponse('error', 'No se pudo cargar el historial.', 500),
      ),
    )
    renderApp(['/assistant'])

    expect(await screen.findByText('No se pudo cargar el historial.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeInTheDocument()
  })

  it('inicia una conversación nueva y limpia el hilo', async () => {
    mockSession()
    server.use(http.post(CHAT_URL, () => HttpResponse.json({ ...REPLY, answer: 'Hola de nuevo' })))
    const user = userEvent.setup()
    renderApp(['/assistant'])

    await sendMessage(user, 'Primera pregunta')
    expect(await screen.findByText('Hola de nuevo')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Nueva' }))

    expect(await screen.findByText('¿En qué puedo ayudarte?')).toBeInTheDocument()
    expect(screen.getByText('Nueva conversación')).toBeInTheDocument()
  })
})
