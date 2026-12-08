import { describe, expect, it, vi } from 'vitest'
import { HttpResponse, http } from 'msw'
import { api } from '../test/handlers'
import { server } from '../test/server'
import { ApiError, apiFetch } from './apiClient'

describe('apiClient', () => {
  it('envía la cookie CSRF en los métodos de escritura', async () => {
    document.cookie = 'csrftoken=cookie-token; path=/'
    server.use(
      http.post(api('/api/test/'), ({ request }) => {
        expect(request.headers.get('x-csrftoken')).toBe('cookie-token')
        return HttpResponse.json({ ok: true })
      }),
    )

    await expect(apiFetch('/api/test/', { method: 'POST', body: { a: 1 } })).resolves.toEqual({
      ok: true,
    })
  })

  it('envía FormData como multipart sin forzar JSON', async () => {
    document.cookie = 'csrftoken=cookie-token; path=/'
    const fetchSpy = vi.spyOn(globalThis, 'fetch')
    server.use(
      http.post(api('/api/upload/'), ({ request }) => {
        // jsdom no permite leer aquí el cuerpo con archivos; se revisa la cabecera.
        expect(request.headers.get('content-type')).toMatch(/^multipart\/form-data; boundary=/)
        expect(request.headers.get('x-csrftoken')).toBe('cookie-token')
        return HttpResponse.json({ ok: true }, { status: 201 })
      }),
    )
    const form = new FormData()
    form.append('name', 'Manual')
    form.append('file', new File(['# Manual'], 'manual.md', { type: 'text/markdown' }))

    await expect(apiFetch('/api/upload/', { method: 'POST', body: form })).resolves.toEqual({
      ok: true,
    })
    expect(fetchSpy.mock.calls.at(-1)?.[1]?.body).toBe(form)
    fetchSpy.mockRestore()
  })

  it('pide un token CSRF al backend si no hay cookie', async () => {
    let csrfCalls = 0
    server.use(
      http.get(api('/api/auth/csrf/'), () => {
        csrfCalls += 1
        return HttpResponse.json({ csrfToken: 'token-from-endpoint' })
      }),
      http.post(api('/api/test/'), ({ request }) => {
        expect(request.headers.get('x-csrftoken')).toBe('token-from-endpoint')
        return HttpResponse.json({ ok: true })
      }),
    )

    await expect(apiFetch('/api/test/', { method: 'POST', body: {} })).resolves.toEqual({
      ok: true,
    })
    expect(csrfCalls).toBe(1)
  })

  it('no envía CSRF en las lecturas y devuelve el JSON', async () => {
    server.use(
      http.get(api('/api/test/'), ({ request }) => {
        expect(request.headers.get('x-csrftoken')).toBeNull()
        return HttpResponse.json({ ok: true })
      }),
    )

    await expect(apiFetch('/api/test/')).resolves.toEqual({ ok: true })
  })

  it('convierte el envelope de error en un ApiError', async () => {
    server.use(
      http.get(api('/api/test/'), () =>
        HttpResponse.json(
          {
            error: {
              code: 'invalid_credentials',
              message: 'Credenciales inválidas.',
              details: { username: ['incorrecto'] },
            },
          },
          { status: 400 },
        ),
      ),
    )

    const error = await apiFetch('/api/test/').catch((value: unknown) => value)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      status: 400,
      code: 'invalid_credentials',
      message: 'Credenciales inválidas.',
      details: { username: ['incorrecto'] },
    })
  })

  it('devuelve undefined en respuestas 204', async () => {
    server.use(
      http.post(api('/api/test/'), () => new HttpResponse(null, { status: 204 })),
    )

    await expect(apiFetch('/api/test/', { method: 'POST' })).resolves.toBeUndefined()
  })
})
