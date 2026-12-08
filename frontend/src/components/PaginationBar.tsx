import TablePagination from '@mui/material/TablePagination'

import { PAGE_SIZE_OPTIONS } from '../services/pagination'

interface PaginationBarProps {
  count: number
  /** Página 1-based, como la API. */
  page: number
  pageSize: number
  onPageChange: (page: number) => void
  onPageSizeChange: (pageSize: number) => void
}

/** Paginación en español sobre el envelope `{count, ...}` de la API. */
export function PaginationBar({
  count,
  page,
  pageSize,
  onPageChange,
  onPageSizeChange,
}: PaginationBarProps) {
  return (
    <TablePagination
      component="div"
      count={count}
      page={page - 1}
      rowsPerPage={pageSize}
      rowsPerPageOptions={PAGE_SIZE_OPTIONS}
      onPageChange={(_, next) => onPageChange(next + 1)}
      onRowsPerPageChange={(event) => onPageSizeChange(Number(event.target.value))}
      labelRowsPerPage="Filas por página"
      labelDisplayedRows={({ from, to, count: total }) => `${from}–${to} de ${total}`}
      getItemAriaLabel={(type) =>
        type === 'next' ? 'Página siguiente' : type === 'previous' ? 'Página anterior' : type
      }
    />
  )
}
