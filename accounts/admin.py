from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "rut", "course", "specialty", "reference_voice")
    list_filter = ("course", "specialty", "reference_voice")
    search_fields = ("user__username", "full_name", "rut", "display_name", "institution")
    autocomplete_fields = ("course",)
