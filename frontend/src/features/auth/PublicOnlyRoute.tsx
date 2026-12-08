import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { FullPageLoader } from '../../components/FullPageLoader'
import { useAuth } from './context'
import { redirectTarget } from './redirect'

export function PublicOnlyRoute() {
  const { isBootstrapping, isAuthenticated } = useAuth()
  const location = useLocation()

  if (isBootstrapping) {
    return <FullPageLoader />
  }
  if (isAuthenticated) {
    return <Navigate to={redirectTarget(location.state)} replace />
  }
  return <Outlet />
}
