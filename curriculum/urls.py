from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path("capitulos/", views.catalog, name="catalog"),
    path("ruta/", RedirectView.as_view(pattern_name="catalog", permanent=False)),
    path("capitulo/<str:code>/", views.chapter_detail, name="chapter"),
    path("capitulo/<str:code>/leccion/<str:lesson_id>/", views.lesson_view, name="lesson"),
    path("capitulo/<str:code>/diferido/", views.deferred_view, name="deferred"),
    path("diagnostico/", views.diagnostic_index, name="diagnostic"),
    path("pronunciacion/nota/", views.pron_record, name="pron_record"),
    path("pronunciacion/minimo/", views.pron_threshold, name="pron_threshold"),
]
