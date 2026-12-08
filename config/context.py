"""Variables disponibles en todas las plantillas."""
from django.conf import settings


def site(request):
    # Correo de contacto para el traductor (MyMemory): sube el límite gratuito de 5.000 a 50.000 caracteres
    # diarios por dirección IP, útil cuando muchos alumnos de un colegio comparten la misma red.
    return {"translator_email": getattr(settings, "TRANSLATOR_CONTACT_EMAIL", "")}
