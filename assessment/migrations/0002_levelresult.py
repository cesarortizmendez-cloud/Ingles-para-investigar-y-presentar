import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("assessment", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LevelResult",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("test", models.CharField(choices=[("ubicacion", "Prueba de ubicación"), ("salida-base20", "Salida · Plan base"),
                                                   ("salida-plan40", "Salida · Plan 40")], max_length=32, verbose_name="Prueba")),
                ("bank_version", models.CharField(max_length=20)),
                ("listening", models.PositiveSmallIntegerField(verbose_name="Listening estimado (5–495)")),
                ("reading", models.PositiveSmallIntegerField(verbose_name="Reading estimado (5–495)")),
                ("total", models.PositiveSmallIntegerField(verbose_name="Total estimado (10–990)")),
                ("level", models.CharField(max_length=4, verbose_name="Nivel MCER")),
                ("detail", models.JSONField(default=dict)),
                ("answers", models.JSONField(default=list)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="level_results",
                                           to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"], "verbose_name": "resultado de prueba de nivel",
                     "verbose_name_plural": "resultados de pruebas de nivel"},
        ),
    ]
