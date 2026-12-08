import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { FullPageLoader } from '../../components/FullPageLoader'
import { useAuth } from './context'

export function ProtectedRoute() {
  const { isBootstrapping, isAuthenticated } = useAuth()
  const location = useLocation()

  if (isBootstrapping) {
    return <FullPageLoader />
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }
  return <Outlet />
}
