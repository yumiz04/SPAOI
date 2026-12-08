from __future__ import annotations

from django.db import models
from django.utils import timezone


class ConfiguracionRiesgo(models.Model):
    """Umbrales del motor de riesgo difuso (tabla ``app.app_configuracion_riesgo``).

    Solo puede existir una configuración activa; las anteriores se conservan
    con ``activo = False`` para mantener trazabilidad. Los valores están en
    días (cobertura y tiempo de entrega) y en coeficiente de variación.
    """

    cobertura_baja = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        help_text="Días de cobertura por debajo de los cuales se considera baja.",
    )
    cobertura_critica = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        help_text="Días de cobertura por debajo de los cuales se considera crítica.",
    )
    variabilidad_alta = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        help_text="Coeficiente de variación a partir del cual se considera alta.",
    )
    activo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = '"app"."app_configuracion_riesgo"'
        verbose_name = "configuración de riesgo"
        verbose_name_plural = "configuraciones de riesgo"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cobertura_baja__gte=0),
                name="app_config_riesgo_cobertura_no_negativa",
            ),
            models.CheckConstraint(
                condition=models.Q(cobertura_critica__gte=0),
                name="app_config_riesgo_critica_no_negativa",
            ),
            models.CheckConstraint(
                condition=models.Q(variabilidad_alta__gte=0),
                name="app_config_riesgo_variabilidad_no_negativa",
            ),
            models.CheckConstraint(
                condition=models.Q(cobertura_critica__lte=models.F("cobertura_baja")),
                name="app_config_riesgo_critica_menor",
            ),
            models.UniqueConstraint(
                fields=["activo"],
                condition=models.Q(activo=True),
                name="app_config_riesgo_una_activa",
            ),
        ]

    def __str__(self) -> str:
        estado = "activa" if self.activo else "inactiva"
        return f"Configuración de riesgo {self.pk} ({estado})"


class EvaluacionRiesgo(models.Model):
    """Evaluación de riesgo de desabasto (tabla ``app.app_evaluacion_riesgo``).

    El nivel sigue la clasificación de presentación de la especificación:
    0–34 bajo, 35–69 medio y 70–100 alto. El puntaje es un cálculo, no un dato
    histórico de AdventureWorks.
    """

    class Nivel(models.TextChoices):
        BAJO = "bajo", "Bajo"
        MEDIO = "medio", "Medio"
        ALTO = "alto", "Alto"

    product_id = models.PositiveIntegerField(help_text="productid de AdventureWorks")
    location_id = models.PositiveIntegerField(help_text="locationid de AdventureWorks")
    fecha = models.DateTimeField(default=timezone.now)
    score = models.DecimalField(
        max_digits=5, decimal_places=2, help_text="Puntaje de riesgo entre 0 y 100."
    )
    nivel = models.CharField(max_length=6, choices=Nivel.choices)
    explicacion = models.TextField()
    detalle = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Salida explicable (H23): fecha de referencia, variables, pertenencias, "
            "reglas activadas, datos faltantes y umbrales usados."
        ),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = '"app"."app_evaluacion_riesgo"'
        verbose_name = "evaluación de riesgo"
        verbose_name_plural = "evaluaciones de riesgo"
        ordering = ["-fecha"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(score__gte=0) & models.Q(score__lte=100),
                name="app_eval_riesgo_score_rango",
            ),
            models.CheckConstraint(
                condition=models.Q(nivel__in=["bajo", "medio", "alto"]),
                name="app_eval_riesgo_nivel_valido",
            ),
        ]
        indexes = [
            models.Index(fields=["product_id"], name="app_eval_riesgo_producto_idx"),
            models.Index(fields=["location_id"], name="app_eval_riesgo_ubicacion_idx"),
            models.Index(fields=["fecha"], name="app_eval_riesgo_fecha_idx"),
            models.Index(fields=["nivel"], name="app_eval_riesgo_nivel_idx"),
            models.Index(
                fields=["product_id", "location_id"],
                name="app_eval_riesgo_prod_ubic_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"Riesgo {self.nivel} ({self.score}) · producto {self.product_id}"
