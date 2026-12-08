from django.urls import path

from . import views

urlpatterns = [
    path("certificado/", views.certificate, name="certificate"),
    path("certificado/<str:code>/pdf/", views.certificate_pdf, name="certificate_pdf"),
    path("certificado/verificar/", views.certificate_verify, name="certificate_verify_form"),
    path("certificado/verificar/<str:code>/", views.certificate_verify, name="certificate_verify"),
    path("certificado/<str:code>/anular/", views.certificate_revoke, name="certificate_revoke"),
    path("panel/", views.panel, name="panel"),
    path("panel/exportar.csv", views.panel_export, name="panel_export"),
    path("panel/alumno/<int:user_id>/", views.panel_student, name="panel_student"),
    path("panel/alumno/<int:user_id>/curso/", views.panel_student_course, name="panel_student_course"),
    path("panel/cursos/", views.panel_courses, name="panel_courses"),
    path("panel/videos/", views.panel_videos, name="panel_videos"),
    path("panel/cursos/<int:pk>/inscripciones/", views.course_toggle, name="course_toggle"),
]
