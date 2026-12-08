from django.contrib import admin
from django.utils import timezone

from .models import Certificate, Course


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "teacher", "active", "n_students", "created_at")
    list_filter = ("active",)
    search_fields = ("name", "code")

    @admin.display(description="Alumnos")
    def n_students(self, obj):
        return obj.students.count()


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("code", "full_name", "rut", "course_name", "reached_level", "chapters_done", "progress_pct",
                    "avg_score", "test_level", "test_total", "issued_at", "revoked")
    list_filter = ("revoked", "reached_level", "test_level", "course_name")
    search_fields = ("code", "full_name", "rut", "user__username")
    readonly_fields = [f.name for f in Certificate._meta.fields if f.name not in ("revoked", "revoked_reason")]
    actions = ["revoke"]

    @admin.action(description="Anular los certificados seleccionados")
    def revoke(self, request, queryset):
        n = queryset.filter(revoked=False).update(revoked=True, revoked_at=timezone.now(), revoked_by=request.user,
                                                  revoked_reason="Anulado desde la administración")
        self.message_user(request, f"{n} certificado(s) anulado(s).")
