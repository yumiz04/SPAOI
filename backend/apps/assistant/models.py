"""Registro de conversaciones y auditoría del agente (H18).

Tablas del esquema ``app``: ``app_conversacion`` (hilo del usuario),
``app_mensaje`` (turnos del usuario y del asistente) y ``app_evento_agente``
(una fila por llamada a herramienta del mensaje del asistente que la originó).
Los eventos guardan argumentos y resultado **resumidos**: nunca filas completas
ni secretos.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class Conversacion(models.Model):
    """Conversación de un usuario con el agente."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversaciones",
    )
    titulo = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = '"app"."app_conversacion"'
        verbose_name = "conversación"
        verbose_name_plural = "conversaciones"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["usuario", "-created_at"], name="app_conv_usuario_fecha_idx"),
        ]

    def __str__(self) -> str:
        return self.titulo or str(self.id)


class Mensaje(models.Model):
    """Turno de una conversación."""

    class Rol(models.TextChoices):
        USUARIO = "user", "Usuario"
        ASISTENTE = "assistant", "Asistente"

    conversacion = models.ForeignKey(
        Conversacion, on_delete=models.CASCADE, related_name="mensajes"
    )
    rol = models.CharField(max_length=10, choices=Rol.choices)
    contenido = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = '"app"."app_mensaje"'
        verbose_name = "mensaje"
        verbose_name_plural = "mensajes"
        ordering = ["created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rol__in=["user", "assistant"]),
                name="app_mensaje_rol_valido",
            ),
        ]
        indexes = [
            models.Index(fields=["conversacion", "created_at"], name="app_mensaje_conv_fecha_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.get_rol_display()} · {self.contenido[:60]}"


class EventoAgente(models.Model):
    """Llamada a una herramienta durante la respuesta del agente."""

    mensaje = models.ForeignKey(Mensaje, on_delete=models.CASCADE, related_name="eventos")
    orden = models.PositiveSmallIntegerField(help_text="Posición de la llamada en el mensaje.")
    herramienta = models.CharField(max_length=60)
    argumentos_resumidos = models.JSONField(default=dict, blank=True)
    resultado_resumido = models.JSONField(default=dict, blank=True)
    ok = models.BooleanField()
    fuente = models.CharField(max_length=200, blank=True)
    duracion_ms = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = '"app"."app_evento_agente"'
        verbose_name = "evento del agente"
        verbose_name_plural = "eventos del agente"
        ordering = ["mensaje_id", "orden"]
        constraints = [
            models.UniqueConstraint(fields=["mensaje", "orden"], name="app_evento_mensaje_orden"),
        ]
        indexes = [
            models.Index(fields=["herramienta"], name="app_evento_herramienta_idx"),
            models.Index(fields=["created_at"], name="app_evento_fecha_idx"),
            models.Index(fields=["ok"], name="app_evento_ok_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.herramienta} · {self.duracion_ms} ms"
