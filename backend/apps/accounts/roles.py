"""Roles del sistema y permisos que otorga cada uno.

Los roles son grupos de Django para que `request.user.groups` y el admin
funcionen sin código propio. Los permisos de dominio (catálogo, inventario,
riesgo, etc.) se añadirán aquí en las historias que crean esos modelos.
"""

from __future__ import annotations

ADMINISTRADOR = "administrador"
ENCARGADO = "encargado"
ANALISTA = "analista"

ROLES = (ADMINISTRADOR, ENCARGADO, ANALISTA)

ROLE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    # El administrador gestiona las cuentas, los lotes y los documentos RAG.
    ADMINISTRADOR: (
        "accounts.add_user",
        "accounts.change_user",
        "accounts.delete_user",
        "accounts.view_user",
        "alerts.change_alerta",
        "alerts.view_alerta",
        "documents.view_documento",
        "documents.view_fragmentodocumento",
        "lots.add_lote",
        "lots.change_lote",
        "lots.delete_lote",
        "lots.view_lote",
    ),
    # El encargado opera el inventario: consulta lotes y atiende alertas.
    ENCARGADO: (
        "accounts.view_user",
        "alerts.change_alerta",
        "alerts.view_alerta",
        "lots.view_lote",
    ),
    # El analista trabaja sobre datos y reportes, sólo lectura.
    ANALISTA: ("alerts.view_alerta", "lots.view_lote"),
}
