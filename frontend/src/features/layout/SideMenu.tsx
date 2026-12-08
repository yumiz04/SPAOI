import DashboardIcon from '@mui/icons-material/Dashboard'
import Inventory2Icon from '@mui/icons-material/Inventory2'
import CategoryIcon from '@mui/icons-material/Category'
import SwapHorizIcon from '@mui/icons-material/SwapHoriz'
import PointOfSaleIcon from '@mui/icons-material/PointOfSale'
import ShoppingCartIcon from '@mui/icons-material/ShoppingCart'
import LocalShippingIcon from '@mui/icons-material/LocalShipping'
import WarningAmberIcon from '@mui/icons-material/WarningAmber'
import EventBusyIcon from '@mui/icons-material/EventBusy'
import TrendingUpIcon from '@mui/icons-material/TrendingUp'
import SmartToyIcon from '@mui/icons-material/SmartToy'
import AdminPanelSettingsIcon from '@mui/icons-material/AdminPanelSettings'
import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import Divider from '@mui/material/Divider'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemIcon from '@mui/material/ListItemIcon'
import ListItemText from '@mui/material/ListItemText'
import Typography from '@mui/material/Typography'
import { Link as RouterLink, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/context'

interface SideMenuProps {
  onNavigate?: () => void
}

export function SideMenu({ onNavigate }: SideMenuProps) {
  const location = useLocation()
  const { user } = useAuth()
  const isAdmin = Boolean(user?.is_superuser || user?.roles.includes('administrador'))

  const items = [
    { label: 'Dashboard', path: '/dashboard', icon: DashboardIcon },
    { label: 'Productos', path: '/products', icon: CategoryIcon },
    { label: 'Inventario', path: '/inventory', icon: Inventory2Icon },
    { label: 'Movimientos', path: '/movements', icon: SwapHorizIcon },
    { label: 'Ventas', path: '/sales', icon: PointOfSaleIcon },
    { label: 'Compras', path: '/purchases', icon: ShoppingCartIcon },
    { label: 'Proveedores', path: '/suppliers', icon: LocalShippingIcon },
    { label: 'Riesgos', path: '/risks', icon: WarningAmberIcon },
    { label: 'Pronósticos', path: '/forecasts', icon: TrendingUpIcon },
    { label: 'Lotes', path: '/lots', icon: EventBusyIcon },
    { label: 'Asistente', path: '/assistant', icon: SmartToyIcon },
    ...(isAdmin
      ? [{ label: 'Administración', path: '/admin', icon: AdminPanelSettingsIcon }]
      : []),
  ]

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <Box sx={{ minHeight: 64, px: 2, display: 'flex', alignItems: 'center', gap: 1.5 }}>
        <Avatar sx={{ bgcolor: 'primary.main', width: 36, height: 36 }}>
          <Inventory2Icon fontSize="small" />
        </Avatar>
        <Box>
          <Typography variant="subtitle1" sx={{ fontWeight: 700, lineHeight: 1.2 }}>
            SPAOI
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Inventarios
          </Typography>
        </Box>
      </Box>
      <Divider />
      <List sx={{ px: 1, py: 1 }} component="nav" aria-label="Secciones">
        {items.map((item) => {
          const Icon = item.icon
          return (
            <ListItemButton
              key={item.path}
              component={RouterLink}
              to={item.path}
              selected={
                location.pathname === item.path ||
                location.pathname.startsWith(`${item.path}/`)
              }
              onClick={onNavigate}
              sx={{ borderRadius: 1, mb: 0.5 }}
            >
              <ListItemIcon sx={{ minWidth: 40 }}>
                <Icon fontSize="small" />
              </ListItemIcon>
              <ListItemText primary={item.label} />
            </ListItemButton>
          )
        })}
      </List>
    </Box>
  )
}
