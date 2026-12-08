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
    # El administrador gestiona las cuentas de usuario.
    ADMINISTRADOR: (
        "accounts.add_user",
        "accounts.change_user",
        "accounts.delete_user",
        "accounts.view_user",
    ),
    # El encargado puede consultar el equipo; sus permisos de inventario
    # llegarán con H05/H08.
    ENCARGADO: ("accounts.view_user",),
    # El analista trabaja sobre datos y reportes, no sobre cuentas.
    ANALISTA: (),
}
