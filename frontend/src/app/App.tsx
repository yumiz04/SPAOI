import { Navigate, Route, Routes } from 'react-router-dom'
import { ProtectedRoute } from '../features/auth/ProtectedRoute'
import { PublicOnlyRoute } from '../features/auth/PublicOnlyRoute'
import { RequireRole } from '../features/auth/RequireRole'
import { AppLayout } from '../features/layout/AppLayout'
import { AssistantPage } from '../pages/AssistantPage'
import { ComingSoonPage } from '../pages/ComingSoonPage'
import { DashboardPage } from '../pages/DashboardPage'
import { InventoryPage } from '../pages/InventoryPage'
import { LoginPage } from '../pages/LoginPage'
import { MovementsPage } from '../pages/MovementsPage'
import { SalesPage } from '../pages/SalesPage'
import { PurchasesPage } from '../pages/PurchasesPage'
import { SuppliersPage } from '../pages/SuppliersPage'
import { LotsPage } from '../pages/LotsPage'
import { NotFoundPage } from '../pages/NotFoundPage'
import { ProductDetailPage } from '../pages/ProductDetailPage'
import { ProductsPage } from '../pages/ProductsPage'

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
          <Route path="/products" element={<ProductsPage />} />
          <Route path="/products/:productId" element={<ProductDetailPage />} />
          <Route path="/inventory" element={<InventoryPage />} />
          <Route path="/movements" element={<MovementsPage />} />
          <Route path="/sales" element={<SalesPage />} />
          <Route path="/purchases" element={<PurchasesPage />} />
          <Route path="/suppliers" element={<SuppliersPage />} />
          <Route
            path="/risks"
            element={
              <ComingSoonPage
                title="Riesgos"
                description="La clasificación de riesgo se habilitará en una historia posterior."
              />
            }
          />
          <Route path="/lots" element={<LotsPage />} />
          <Route path="/assistant" element={<AssistantPage />} />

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
