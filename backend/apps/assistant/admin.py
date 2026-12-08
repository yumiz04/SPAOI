"""Consulta de conversaciones y auditoría del agente en el admin de Django (H18).

El registro es de solo lectura: no se crean ni se editan conversaciones,
mensajes o eventos desde el admin. Sólo un superusuario puede borrarlos.
"""

from django.contrib import admin

from apps.assistant.models import Conversacion, EventoAgente, Mensaje


class ReadOnlyAdminMixin:
    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


class MensajeInline(ReadOnlyAdminMixin, admin.TabularInline):
    model = Mensaje
    fields = ("created_at", "rol", "contenido")
    readonly_fields = fields
    extra = 0
    show_change_link = True


class EventoAgenteInline(ReadOnlyAdminMixin, admin.TabularInline):
    model = EventoAgente
    fields = (
        "orden",
        "herramienta",
        "ok",
        "duracion_ms",
        "argumentos_resumidos",
        "resultado_resumido",
        "fuente",
    )
    readonly_fields = fields
    extra = 0


@admin.register(Conversacion)
class ConversacionAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("titulo", "usuario", "created_at", "total_mensajes")
    list_filter = ("created_at",)
    search_fields = ("titulo", "usuario__username", "id")
    readonly_fields = ("id", "usuario", "titulo", "created_at")
    date_hierarchy = "created_at"
    list_select_related = ("usuario",)
    inlines = [MensajeInline]

    @admin.display(description="mensajes")
    def total_mensajes(self, obj):
        return obj.mensajes.count()


@admin.register(Mensaje)
class MensajeAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("id", "conversacion", "rol", "resumen", "created_at")
    list_filter = ("rol", "created_at")
    search_fields = ("contenido", "conversacion__titulo", "conversacion__usuario__username")
    readonly_fields = ("conversacion", "rol", "contenido", "created_at")
    list_select_related = ("conversacion",)
    inlines = [EventoAgenteInline]

    @admin.display(description="contenido")
    def resumen(self, obj):
        return obj.contenido[:80]


@admin.register(EventoAgente)
class EventoAgenteAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("herramienta", "ok", "duracion_ms", "usuario", "mensaje", "created_at")
    list_filter = ("herramienta", "ok", "created_at")
    search_fields = ("herramienta", "mensaje__conversacion__usuario__username")
    readonly_fields = (
        "mensaje",
        "orden",
        "herramienta",
        "ok",
        "duracion_ms",
        "argumentos_resumidos",
        "resultado_resumido",
        "fuente",
        "created_at",
    )
    date_hierarchy = "created_at"
    list_select_related = ("mensaje__conversacion__usuario",)

    @admin.display(description="usuario")
    def usuario(self, obj):
        return obj.mensaje.conversacion.usuario
