"""Consulta de documentos RAG en el admin de Django.

La carga y la reindexación se hacen desde la pantalla de administración de la
SPA (``/admin/documents``), que pasa por la validación y la indexación.
"""

from django.contrib import admin

from apps.documents.models import Documento, FragmentoDocumento


class ReadOnlyAdminMixin:
    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Documento)
class DocumentoAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = (
        "nombre",
        "version",
        "tipo",
        "estado",
        "vigente",
        "total_fragmentos",
        "proveedor_embeddings",
        "fecha_carga",
    )
    list_filter = ("estado", "vigente", "tipo", "proveedor_embeddings")
    search_fields = ("nombre", "nombre_archivo", "sha256")
    exclude = ("texto",)
    list_select_related = ("cargado_por",)


@admin.register(FragmentoDocumento)
class FragmentoDocumentoAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("documento", "orden", "pagina")
    search_fields = ("contenido", "documento__nombre")
    exclude = ("embedding",)
    list_select_related = ("documento",)
