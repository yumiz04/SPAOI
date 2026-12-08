import type { Category, ProductDetail, ProductListItem } from '../features/catalog/types'
import type { InventoryRow, LocationRef } from '../features/inventory/types'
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
