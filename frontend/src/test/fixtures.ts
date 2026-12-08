import type { Category, ProductDetail, ProductListItem } from '../features/catalog/types'
import type { DashboardSummary } from '../features/dashboard/api'
import type { InventoryRow, LocationRef } from '../features/inventory/types'
import type { Lot } from '../features/lots/api'
import type { Movement } from '../features/movements/api'
import type { PurchaseOrder } from '../features/purchases/api'
import type { SalesSummary, SalesTrend } from '../features/sales/api'
import type { Supplier } from '../features/suppliers/api'
import type { PaginatedResponse } from '../services/types'

export function page<T>(results: T[], count = results.length): PaginatedResponse<T> {
  return { count, next: null, previous: null, results }
}

export const MOUNTAIN: ProductListItem = {
  id: 776,
  product_number: 'BK-M82B-42',
  name: 'Mountain-100 Black, 42',
  color: 'Black',
  size: '42',
  list_price: '3374.9900',
  category: { id: 1, name: 'Bikes' },
  subcategory: { id: 1, name: 'Mountain Bikes' },
  is_discontinued: true,
  sell_end_date: '2012-05-29T00:00:00Z',
}

export const ADJUSTABLE_RACE: ProductListItem = {
  id: 1,
  product_number: 'AR-5381',
  name: 'Adjustable Race',
  color: null,
  size: null,
  list_price: '0.0000',
  category: null,
  subcategory: null,
  is_discontinued: false,
  sell_end_date: null,
}

export const MOUNTAIN_DETAIL: ProductDetail = {
  ...MOUNTAIN,
  subcategory: { id: 1, name: 'Mountain Bikes', category: { id: 1, name: 'Bikes' } },
  make_flag: true,
  finished_goods_flag: true,
  standard_cost: '1898.0944',
  safety_stock_level: 100,
  reorder_point: 75,
  weight: '20.77',
  size_unit_measure: { code: 'CM', name: 'Centimeter' },
  weight_unit_measure: { code: 'LB', name: 'US pound' },
  days_to_manufacture: 4,
  product_line: 'M',
  product_class: 'H',
  style: 'U',
  sell_start_date: '2011-05-31T00:00:00Z',
  discontinued_date: null,
  modified_date: '2014-02-08T10:01:36.827000Z',
}

export const CATEGORIES: Category[] = [
  {
    id: 1,
    name: 'Bikes',
    subcategories: [
      { id: 1, name: 'Mountain Bikes' },
      { id: 2, name: 'Road Bikes' },
    ],
  },
  { id: 3, name: 'Clothing', subcategories: [{ id: 21, name: 'Socks' }] },
]

export const LOCATIONS: LocationRef[] = [
  { id: 60, name: 'Final Assembly' },
  { id: 7, name: 'Finished Goods Storage' },
  { id: 50, name: 'Subassembly' },
]

export const INVENTORY: InventoryRow[] = [
  {
    product: { id: 776, product_number: 'BK-M82B-42', name: 'Mountain-100 Black, 42' },
    location: { id: 7, name: 'Finished Goods Storage' },
    quantity: 78,
    shelf: 'N/A',
    bin: 0,
    modified_date: '2011-05-01T00:00:00Z',
  },
  {
    product: { id: 776, product_number: 'BK-M82B-42', name: 'Mountain-100 Black, 42' },
    location: { id: 60, name: 'Final Assembly' },
    quantity: 116,
    shelf: 'N/A',
    bin: 0,
    modified_date: '2011-05-01T00:00:00Z',
  },
  {
    product: { id: 853, product_number: 'TG-W091-M', name: "Women's Tights, M" },
    location: { id: 7, name: 'Finished Goods Storage' },
    quantity: 0,
    shelf: 'N/A',
    bin: 0,
    modified_date: '2011-05-01T00:00:00Z',
  },
]

// --- H13 -------------------------------------------------------------------

export const WATER_BOTTLE_DETAIL: ProductDetail = {
  ...MOUNTAIN_DETAIL,
  id: 870,
  product_number: 'WB-H098',
  name: 'Water Bottle - 30 oz.',
  color: null,
  size: null,
  list_price: '4.9900',
  category: { id: 4, name: 'Accessories' },
  subcategory: { id: 28, name: 'Bottles and Cages', category: { id: 4, name: 'Accessories' } },
  is_discontinued: false,
  sell_end_date: null,
}

const WATER_BOTTLE_REF = { id: 870, product_number: 'WB-H098', name: 'Water Bottle - 30 oz.' }

export const MOVEMENTS: Movement[] = [
  {
    id: 212385,
    product: WATER_BOTTLE_REF,
    date: '2014-06-30T00:00:00Z',
    transaction_type: 'S',
    transaction_type_label: 'Salida por venta',
    direction: 'salida',
    quantity: 1,
    reference_order_id: 75104,
    reference_order_line_id: 1,
    unit_cost: '4.9900',
  },
  {
    id: 200001,
    product: WATER_BOTTLE_REF,
    date: '2013-12-09T00:00:00Z',
    transaction_type: 'P',
    transaction_type_label: 'Entrada por compra',
    direction: 'entrada',
    quantity: 1500,
    reference_order_id: 4009,
    reference_order_line_id: 8831,
    unit_cost: '1.8700',
  },
]

export const SALES: SalesSummary[] = [
  { product: WATER_BOTTLE_REF, units_sold: 9, orders: 9, line_amount: '44.91' },
  {
    product: { id: 776, product_number: 'BK-M82B-42', name: 'Mountain-100 Black, 42' },
    units_sold: 2,
    orders: 1,
    line_amount: '4049.99',
  },
]

export const SALES_TREND: SalesTrend = {
  date_from: '2014-04-01',
  date_to: '2014-06-30',
  product_id: null,
  results: [
    { month: '2014-04', units_sold: 5313, orders: 2115 },
    { month: '2014-06', units_sold: 2130, orders: 939 },
  ],
}

export const PURCHASE_ORDERS: PurchaseOrder[] = [
  {
    id: 4009,
    order_date: '2013-11-09T00:00:00Z',
    ship_date: '2013-12-04T00:00:00Z',
    vendor: { id: 1546, name: 'Green Lake Bike Company' },
    status: 2,
    status_label: 'Aprobada',
    total: '16406.50',
    units_ordered: 1500,
    units_received: 1500,
  },
  {
    id: 1,
    order_date: '2011-04-16T00:00:00Z',
    ship_date: '2011-04-25T00:00:00Z',
    vendor: { id: 1580, name: 'Litware, Inc.' },
    status: 4,
    status_label: 'Completa',
    total: '222.11',
    units_ordered: 4,
    units_received: 3,
  },
]

export const SUPPLIERS: Supplier[] = [
  {
    id: 1546,
    name: 'Green Lake Bike Company',
    account_number: 'GREENLA0001',
    credit_rating: 1,
    preferred: true,
    active: true,
    product_count: 3,
    average_lead_time_days: '45.0',
    min_lead_time_days: 45,
    max_lead_time_days: 45,
    historical_average_lead_time_days: '25.0',
  },
  {
    id: 1600,
    name: 'Old Vendor',
    account_number: 'OLDVEND0001',
    credit_rating: 3,
    preferred: false,
    active: false,
    product_count: 0,
    average_lead_time_days: null,
    min_lead_time_days: null,
    max_lead_time_days: null,
    historical_average_lead_time_days: null,
  },
]

function lot(overrides: Partial<Lot>): Lot {
  return {
    id: 1,
    lot_code: 'DEMO-776-07-A',
    product: { id: 776, product_number: 'BK-M82B-42', name: 'Mountain-100 Black, 42' },
    location: { id: 7, name: 'Finished Goods Storage' },
    received_at: '2026-10-29T00:00:00Z',
    expires_at: '2026-12-13T00:00:00Z',
    quantity: 12,
    days_to_expiry: 5,
    expiry_status: 'proximo',
    created_at: '2026-12-01T00:00:00Z',
    updated_at: '2026-12-01T00:00:00Z',
    ...overrides,
  }
}

export const LOTS: Lot[] = [
  lot({
    id: 1,
    lot_code: 'DEMO-870-07-A',
    expires_at: '2026-12-06T00:00:00Z',
    days_to_expiry: -2,
    expiry_status: 'caducado',
    quantity: 3,
  }),
  lot({ id: 2 }),
  lot({
    id: 3,
    lot_code: 'DEMO-776-60-A',
    location: { id: 60, name: 'Final Assembly' },
    expires_at: '2027-01-27T00:00:00Z',
    days_to_expiry: 50,
    expiry_status: 'vigente',
    quantity: 8,
  }),
  lot({
    id: 4,
    lot_code: 'DEMO-853-07-A',
    product: null,
    expires_at: null,
    days_to_expiry: null,
    expiry_status: 'sin_caducidad',
    quantity: 20,
  }),
]

/** Resumen del dashboard sin evaluaciones de riesgo (H14). */
export const DASHBOARD_SUMMARY: DashboardSummary = {
  generated_at: '2026-12-08T10:00:00Z',
  reference_date: '2026-12-08',
  kpis: [
    {
      key: 'units_in_stock',
      label: 'Unidades en existencia',
      value: 335974,
      kind: 'calculo',
      description: 'Suma de las existencias actuales de todas las ubicaciones.',
      source: 'AdventureWorks · production.productinventory',
    },
    {
      key: 'high_risk_products',
      label: 'Productos en riesgo alto',
      value: null,
      kind: 'calculo',
      description: 'Pares producto–ubicación cuya evaluación de riesgo más reciente es alta.',
      source: 'SPAOI · app.app_evaluacion_riesgo',
    },
    {
      key: 'pending_purchase_orders',
      label: 'Órdenes de compra abiertas',
      value: 237,
      kind: 'calculo',
      description: 'Órdenes en estado pendiente o aprobada.',
      source: 'AdventureWorks · purchasing.purchaseorderheader',
    },
  ],
  expiry_alerts: {
    kind: 'calculo',
    total: 2,
    by_severity: { baja: 0, media: 1, alta: 0, critica: 1 },
    results: [
      {
        id: 12,
        product: { id: 870, product_number: 'WB-H098', name: 'Water Bottle - 30 oz.' },
        location: { id: 7, name: 'Finished Goods Storage' },
        severity: 'critica',
        message: 'El lote L-01 caduca hoy.',
        created_at: '2026-12-08T09:00:00Z',
      },
      {
        id: 11,
        product: { id: 853, product_number: 'TG-W091-M', name: "Women's Tights, M" },
        location: { id: 60, name: null },
        severity: 'media',
        message: 'El lote L-02 caduca en 20 días.',
        created_at: '2026-12-07T09:00:00Z',
      },
    ],
  },
  high_risk: { kind: 'calculo', available: false, total: null, results: [] },
  pending_purchase_orders: {
    kind: 'historico',
    total: 237,
    results: [PURCHASE_ORDERS[0]],
  },
}
