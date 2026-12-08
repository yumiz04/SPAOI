import { Navigate, Route, Routes } from 'react-router-dom'
import { ProtectedRoute } from '../features/auth/ProtectedRoute'
import { PublicOnlyRoute } from '../features/auth/PublicOnlyRoute'
import { RequireRole } from '../features/auth/RequireRole'
import { AppLayout } from '../features/layout/AppLayout'
import { ComingSoonPage } from '../pages/ComingSoonPage'
import { DashboardPage } from '../pages/DashboardPage'
import { LoginPage } from '../pages/LoginPage'
import { NotFoundPage } from '../pages/NotFoundPage'

export function App() {
  return (
    <Routes>
      <Route element={<PublicOnlyRoute />}>
        <Route path="/login" element={<LoginPage />} />
      </Route>

      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route
            path="/products"
            element={
              <ComingSoonPage
                title="Productos"
                description="El catálogo de productos se habilitará en una historia posterior."
              />
            }
          />
          <Route
            path="/inventory"
            element={
              <ComingSoonPage
                title="Inventario"
                description="Las existencias por ubicación se habilitarán en una historia posterior."
              />
            }
          />
          <Route
            path="/movements"
            element={
              <ComingSoonPage
                title="Movimientos"
                description="El historial de movimientos se habilitará en una historia posterior."
              />
            }
          />
          <Route
            path="/sales"
            element={
              <ComingSoonPage
                title="Ventas"
                description="El resumen de ventas se habilitará en una historia posterior."
              />
            }
          />
          <Route
            path="/purchases"
            element={
              <ComingSoonPage
                title="Compras"
                description="Las órdenes de compra se habilitarán en una historia posterior."
              />
            }
          />
          <Route
            path="/suppliers"
            element={
              <ComingSoonPage
                title="Proveedores"
                description="Los indicadores de proveedores se habilitarán en una historia posterior."
              />
            }
          />
          <Route
            path="/risks"
            element={
              <ComingSoonPage
                title="Riesgos"
                description="La clasificación de riesgo se habilitará en una historia posterior."
              />
            }
          />
          <Route
            path="/lots"
            element={
              <ComingSoonPage
                title="Lotes"
                description="Los lotes y caducidades se habilitarán en una historia posterior."
              />
            }
          />
          <Route
            path="/assistant"
            element={
              <ComingSoonPage
                title="Asistente"
                description="El asistente conversacional se habilitará en una historia posterior."
              />
            }
          />

          <Route element={<RequireRole roles={['administrador']} />}>
            <Route
              path="/admin"
              element={
                <ComingSoonPage
                  title="Administración"
                  description="La administración de usuarios, parámetros y documentos se habilitará en una historia posterior."
                />
              }
            />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
