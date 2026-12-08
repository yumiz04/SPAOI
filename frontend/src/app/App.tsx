import { Navigate, Route, Routes } from 'react-router-dom'
import { ProtectedRoute } from '../features/auth/ProtectedRoute'
import { PublicOnlyRoute } from '../features/auth/PublicOnlyRoute'
import { RequireRole } from '../features/auth/RequireRole'
import { AppLayout } from '../features/layout/AppLayout'
import { AdminPage } from '../pages/AdminPage'
import { AssistantPage } from '../pages/AssistantPage'
import { DashboardPage } from '../pages/DashboardPage'
import { DocumentsAdminPage } from '../pages/DocumentsAdminPage'
import { ForecastsPage } from '../pages/ForecastsPage'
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
import { RiskSettingsPage } from '../pages/RiskSettingsPage'
import { RisksPage } from '../pages/RisksPage'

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
          <Route path="/risks" element={<RisksPage />} />
          <Route path="/forecasts" element={<ForecastsPage />} />
          <Route path="/lots" element={<LotsPage />} />
          <Route path="/assistant" element={<AssistantPage />} />

          <Route element={<RequireRole roles={['administrador']} />}>
            <Route path="/admin" element={<AdminPage />} />
            <Route path="/admin/documents" element={<DocumentsAdminPage />} />
            <Route path="/admin/risk-parameters" element={<RiskSettingsPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
