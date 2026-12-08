import type { ReactNode } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError } from '../../services/apiClient'
import { authKeys, getCurrentUser, loginRequest, logoutRequest } from './api'
import { AuthContext } from './context'
import type { AuthUser, LoginCredentials } from './types'

interface AuthProviderProps {
  children: ReactNode
}

function isUnauthenticated(error: unknown): boolean {
  return error instanceof ApiError && error.code === 'not_authenticated'
}

export function AuthProvider({ children }: AuthProviderProps) {
  const queryClient = useQueryClient()

  const meQuery = useQuery({
    queryKey: authKeys.me,
    queryFn: getCurrentUser,
    retry: false,
    staleTime: 5 * 60 * 1000,
  })

  const loginMutation = useMutation({ mutationFn: loginRequest })
  const logoutMutation = useMutation({ mutationFn: logoutRequest })

  const user = meQuery.data ?? null

  const bootstrapError =
    meQuery.isError && !isUnauthenticated(meQuery.error)
      ? meQuery.error instanceof ApiError
        ? meQuery.error.message
        : 'No se pudo conectar con el servidor.'
      : null

  async function login(credentials: LoginCredentials): Promise<AuthUser> {
    const response = await loginMutation.mutateAsync(credentials)
    queryClient.setQueryData(authKeys.me, response.user)
    return response.user
  }

  async function logout(): Promise<void> {
    try {
      await logoutMutation.mutateAsync()
    } catch (error) {
      // La sesión ya no existe en el servidor: se limpia el estado local.
      if (!isUnauthenticated(error)) {
        throw error
      }
    }
    queryClient.setQueryData(authKeys.me, null)
    queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== authKeys.me[0] })
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: user !== null,
        isBootstrapping: meQuery.isPending,
        bootstrapError,
        isLoggingIn: loginMutation.isPending,
        isLoggingOut: logoutMutation.isPending,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}
