from django.contrib import admin

from .models import DiagnosticResult, RubricScore


@admin.register(RubricScore)
class RubricScoreAdmin(admin.ModelAdmin):
    list_display = ("attempt", "rubric_code", "rater_kind", "total", "passed", "created_at")
    list_filter = ("rubric_code", "rater_kind", "passed")


@admin.register(DiagnosticResult)
class DiagnosticResultAdmin(admin.ModelAdmin):
    list_display = ("user", "package_version", "created_at")


from .models import LevelResult  # noqa: E402


@admin.register(LevelResult)
class LevelResultAdmin(admin.ModelAdmin):
    list_display = ("user", "test", "level", "total", "listening", "reading", "created_at")
    list_filter = ("test", "level")
    search_fields = ("user__username",)
