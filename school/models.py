import secrets

from django.conf import settings
from django.db import models

# Sin letras ni números que se confunden al dictar o copiar (0/O, 1/I/L).
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def random_code(n: int) -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(n))


def new_course_code() -> str:
    while True:
        code = random_code(6)
        if not Course.objects.filter(code=code).exists():
            return code


def new_certificate_code() -> str:
    while True:
        code = f"{random_code(4)}-{random_code(4)}"
        if not Certificate.objects.filter(code=code).exists():
            return code


class Course(models.Model):
    """Curso o grupo de alumnos. El profesor entrega el código y el alumno lo escribe al registrarse."""
    name = models.CharField("Nombre del curso", max_length=120)
    code = models.CharField("Código de inscripción", max_length=12, unique=True, blank=True,
                            help_text="Se genera solo si lo deja vacío. Los alumnos lo escriben al crear su cuenta.")
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="courses_taught", verbose_name="Profesor/a")
    description = models.CharField("Descripción", max_length=255, blank=True)
    active = models.BooleanField("Acepta inscripciones", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "curso"
        verbose_name_plural = "cursos"

    def __str__(self):
        return f"{self.name} ({self.code})"

    def save(self, *args, **kwargs):
        self.code = (self.code or "").strip().upper() or new_course_code()
        super().save(*args, **kwargs)


class Certificate(models.Model):
    """Certificado de avance: una foto del avance y del puntaje del alumno al momento de emitirlo.

    El administrador puede anularlo; la página pública de verificación muestra si sigue vigente.
    """
    code = models.CharField("Código de verificación", max_length=12, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="certificates")
    full_name = models.CharField("Nombre", max_length=160)
    rut = models.CharField("RUT", max_length=12, blank=True)
    course_name = models.CharField("Curso", max_length=120, blank=True)
    course_code = models.CharField("Código del curso", max_length=12, blank=True)
    reached_level = models.CharField("Nivel completado en capítulos", max_length=4, blank=True)
    current_level = models.CharField("Nivel en curso", max_length=4, blank=True)
    chapters_done = models.PositiveIntegerField("Capítulos aprobados", default=0)
    chapters_total = models.PositiveIntegerField("Capítulos disponibles", default=0)
    progress_pct = models.PositiveIntegerField("Avance (%)", default=0)
    avg_score = models.PositiveIntegerField("Puntaje promedio de ejercicios (%)", null=True, blank=True)
    test_name = models.CharField("Prueba de nivel", max_length=80, blank=True)
    test_level = models.CharField("Nivel MCER estimado", max_length=4, blank=True)
    test_total = models.PositiveIntegerField("Puntaje total (10–990)", null=True, blank=True)
    test_listening = models.PositiveIntegerField("Listening (5–495)", null=True, blank=True)
    test_reading = models.PositiveIntegerField("Reading (5–495)", null=True, blank=True)
    test_date = models.DateTimeField("Fecha de la prueba", null=True, blank=True)
    detail = models.JSONField("Detalle por nivel", default=dict, blank=True)
    issued_at = models.DateTimeField("Emitido", auto_now_add=True)
    revoked = models.BooleanField("Anulado", default=False)
    revoked_reason = models.CharField("Motivo de anulación", max_length=255, blank=True)
    revoked_at = models.DateTimeField("Anulado el", null=True, blank=True)
    revoked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+", verbose_name="Anulado por")

    class Meta:
        ordering = ["-issued_at"]
        verbose_name = "certificado"
        verbose_name_plural = "certificados"

    def __str__(self):
        return f"{self.code} · {self.full_name}{' (anulado)' if self.revoked else ''}"
