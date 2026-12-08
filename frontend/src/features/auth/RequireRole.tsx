import { Outlet } from 'react-router-dom'
import { ForbiddenPage } from '../../pages/ForbiddenPage'
import { useAuth } from './context'

interface RequireRoleProps {
  roles: readonly string[]
}

export function RequireRole({ roles }: RequireRoleProps) {
  const { user } = useAuth()

  if (!user) {
    return null
  }
  const allowed = user.is_superuser || user.roles.some((role) => roles.includes(role))
  return allowed ? <Outlet /> : <ForbiddenPage />
}
