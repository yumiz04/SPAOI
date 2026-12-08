import { apiFetch } from '../../services/apiClient'
import type { AuthUser, LoginCredentials, LoginResponse } from './types'

export const authKeys = {
  me: ['auth', 'me'] as const,
}

export function getCurrentUser(): Promise<AuthUser> {
  return apiFetch<AuthUser>('/api/auth/me/')
}

export function loginRequest(credentials: LoginCredentials): Promise<LoginResponse> {
  return apiFetch<LoginResponse>('/api/auth/login/', {
    method: 'POST',
    body: credentials,
  })
}

export function logoutRequest(): Promise<void> {
  return apiFetch<void>('/api/auth/logout/', { method: 'POST' })
}
