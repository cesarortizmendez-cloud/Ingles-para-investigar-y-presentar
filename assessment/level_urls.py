from django.urls import path

from . import level_views as views

urlpatterns = [
    path("", views.level_index, name="level_index"),
    path("prueba/<slug:slug>/", views.level_test, name="level_test"),
    path("resultado/<int:pk>/", views.level_result, name="level_result"),
]
