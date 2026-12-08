"""Rutas antiguas de los planes por días (Base 20 y Plan 40): hoy redirigen a los capítulos."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.old_calendar),
    path("dia/<int:n>/", views.old_day, {"program": "plan40"}),
    path("<slug:program>/", views.old_calendar),
    path("<slug:program>/dia/<int:n>/", views.old_day),
]
