from django.conf import settings
from django.db import models

from learning_core import rubrics


class RubricScore(models.Model):
    RATER_KINDS = [
        (rubrics.RATER_SELF, "Autoevaluación"),
        (rubrics.RATER_HUMAN, "Evaluador humano"),
        (rubrics.RATER_AUTO, "Automático orientativo (no calibrado)"),
    ]

    attempt = models.ForeignKey("activities.Attempt", on_delete=models.CASCADE, related_name="rubric_scores")
    rater = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    rater_kind = models.CharField(max_length=24, choices=RATER_KINDS)
    rubric_code = models.CharField(max_length=20)
    scores = models.JSONField()  # {"task": 3, ...}
    total = models.FloatField()
    passed = models.BooleanField()
    essential_below_min = models.JSONField(default=list)
    notes = models.TextField("Prioridades de mejora / comentarios", blank=True)
    conditions = models.CharField("Condiciones (ayudas, notas, intentos)", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "evaluación con rúbrica"
        verbose_name_plural = "evaluaciones con rúbrica"

    def __str__(self):
        return f"{self.attempt} · {self.rubric_code} · {self.total:.0f} ({self.rater_kind})"


class DiagnosticResult(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="diagnostics")
    package_version = models.CharField(max_length=20)
    estimates = models.JSONField()
    recommendation = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "resultado de diagnóstico"


class LevelResult(models.Model):
    """Resultado de una prueba de nivel (ubicación o cierre de un nivel) con puntaje estimado tipo TOEIC L&R."""
    TESTS = [("ubicacion", "Prueba de ubicación"), ("salida-base20", "Prueba de nivel A2"),
             ("salida-plan40", "Prueba de nivel B1"), ("nivel-b2", "Prueba de nivel B2")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="level_results")
    test = models.CharField("Prueba", max_length=32, choices=TESTS)
    bank_version = models.CharField(max_length=20)
    listening = models.PositiveSmallIntegerField("Listening estimado (5–495)")
    reading = models.PositiveSmallIntegerField("Reading estimado (5–495)")
    total = models.PositiveSmallIntegerField("Total estimado (10–990)")
    level = models.CharField("Nivel MCER", max_length=4)
    detail = models.JSONField(default=dict)    # aciertos por nivel y sección
    answers = models.JSONField(default=list)   # [{id, chosen, correct}]
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "resultado de prueba de nivel"
        verbose_name_plural = "resultados de pruebas de nivel"

    def __str__(self):
        return f"{self.user} · {self.get_test_display()} · {self.level} ({self.total})"
