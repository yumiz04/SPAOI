"""Permisos de DRF basados en roles.

Una vista declara los roles permitidos::

    class InventoryAdminView(APIView):
        permission_classes = [IsAuthenticated, HasRole]
        allowed_roles = (ADMINISTRADOR, ENCARGADO)

Si la vista no declara `allowed_roles`, el permiso deniega (fail closed).
"""

from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    message = "No tiene el rol requerido para esta acción."

    def has_permission(self, request, view) -> bool:
        allowed_roles = getattr(view, "allowed_roles", ())
        if not allowed_roles:
            return False
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.groups.filter(name__in=allowed_roles).exists()
