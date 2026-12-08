import { useQuery } from '@tanstack/react-query'
import { inventoryKeys, listLocations } from './api'

/** Ubicaciones de AdventureWorks, compartidas en caché entre vistas. */
export function useLocations() {
  return useQuery({ queryKey: inventoryKeys.locations, queryFn: listLocations })
}

/** Nombre de una ubicación si la lista ya se cargó. */
export function useLocationName(locationId: number | null): string | undefined {
  const locations = useLocations()
  return locations.data?.results.find((location) => location.id === locationId)?.name
}
