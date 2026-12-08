export interface AuthUser {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  full_name: string
  roles: string[]
  is_staff: boolean
  is_superuser: boolean
}

export interface LoginCredentials {
  username: string
  password: string
}

export interface LoginResponse {
  user: AuthUser
  csrfToken: string
}
