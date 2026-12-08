"""Cursos con código, registro con RUT, certificado en PDF con verificación y panel del profesor."""
import re

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import Profile
from activities.models import Attempt
from assessment.models import LevelResult
from curriculum.models import ContentPackage
from curriculum.services import import_directory

from .models import Certificate, Course

STATIC = {"STORAGES": {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                       "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}}
PWD = "Clave-larga-para-probar-77"


def complete(user, code, score=1.0):
    pkg = ContentPackage.objects.get(code=code, is_current=True)
    for lsn in pkg.data["lessons"]:
        for a in lsn["activities"]:
            Attempt.objects.create(user=user, package=pkg, chapter_code=code, lesson_id=lsn["id"], activity_id=a["id"],
                                   activity_type=a["type"], status="corregido", score=score, correct=True,
                                   response={"text": "x"})
    # vocabulario pronunciado con nota 100 (cuenta para el avance desde que la pronunciación es requisito)
    from curriculum import course_map
    from curriculum.models import PronunciationScore
    for words in course_map.vocab_words(pkg).values():
        for w in words:
            PronunciationScore.objects.update_or_create(user=user, chapter_code=code, text=w, defaults={"best": 100})


@override_settings(**STATIC)
class SchoolTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        import_directory()
        cls.teacher = get_user_model().objects.create_user("profe", password=PWD, is_staff=True)
        cls.course = Course.objects.create(name="Inglés 1° medio A", teacher=cls.teacher)

    def signup(self, name="Camila Rojas Soto", rut="12.345.678-5", code=None, **extra):
        data = {"full_name": name, "rut": rut, "email": "", "course_code": code if code is not None else self.course.code,
                "password1": PWD, "password2": PWD, **extra}
        return self.client.post(reverse("signup"), data)

    def test_course_code_is_generated(self):
        self.assertRegex(self.course.code, r"^[A-Z2-9]{6}$")
        self.assertEqual(Course.objects.create(name="Otro", code=" abc123 ").code, "ABC123")

    def test_signup_with_rut_and_course_then_login_with_rut(self):
        r = self.client.get(reverse("signup") + f"?curso={self.course.code}")
        self.assertContains(r, f'value="{self.course.code}"')
        r = self.signup()
        self.assertRedirects(r, reverse("home"), fetch_redirect_response=False)
        user = get_user_model().objects.get(username="12345678-5")
        prof = Profile.objects.get(user=user)
        self.assertEqual((prof.full_name, prof.rut, prof.course), ("Camila Rojas Soto", "12345678-5", self.course))
        self.assertEqual(user.first_name, "Camila")
        self.client.logout()
        r = self.client.post(reverse("login"), {"username": "12.345.678-5", "password": PWD})
        self.assertEqual(r.status_code, 302)
        r = self.client.get(reverse("home"))
        self.assertContains(r, "Inglés 1° medio A")

    def test_signup_validations(self):
        r = self.signup(rut="12.345.678-4")
        self.assertContains(r, "dígito verificador")
        r = self.signup(code="NOEXIS")
        self.assertContains(r, "No existe un curso con ese código")
        self.course.active = False
        self.course.save()
        self.assertContains(self.signup(), "ya no acepta inscripciones")
        self.course.active = True
        self.course.save()
        self.assertEqual(self.signup(code="").status_code, 302)          # el código es opcional
        self.client.logout()
        self.assertContains(self.signup(name="Otra Persona"), "Ya existe una cuenta con ese RUT")

    def test_profile_join_course_and_rut(self):
        user = get_user_model().objects.create_user("antiguo", password=PWD)
        self.client.login(username="antiguo", password=PWD)
        r = self.client.post(reverse("profile"), {"full_name": "Pedro Pérez", "rut": "10.000.013-k",
                                                  "course_code": self.course.code.lower(), "specialty": "industrial",
                                                  "paper_familiarity": "nunca", "reference_voice": "en-US",
                                                  "keep_recordings_days": 0})
        self.assertEqual(r.status_code, 302)
        prof = Profile.objects.get(user=user)
        self.assertEqual((prof.rut, prof.course, prof.full_name), ("10000013-K", self.course, "Pedro Pérez"))
        self.client.logout()
        # una cuenta antigua puede ingresar con su RUT aunque su usuario sea otro
        self.assertEqual(self.client.post(reverse("login"), {"username": "10000013k", "password": PWD}).status_code, 302)

    def test_certificate_pdf_verify_and_revoke(self):
        self.signup()
        user = get_user_model().objects.get(username="12345678-5")
        for c in [f"B{i:02d}" for i in range(1, 11)] + ["B11"]:
            complete(user, c)
        LevelResult.objects.create(user=user, test="ubicacion", bank_version="1.1.0", listening=150, reading=160,
                                   total=310, level="A2", detail={}, answers=[])
        r = self.client.get(reverse("certificate"))
        self.assertContains(r, "Camila Rojas Soto")
        self.assertContains(r, "12.345.678-5")
        self.assertContains(r, "<strong>11</strong> de 62")
        r = self.client.post(reverse("certificate"))
        cert = Certificate.objects.get(user=user)
        self.assertRedirects(r, reverse("certificate_pdf", args=[cert.code]), fetch_redirect_response=False)
        self.assertEqual((cert.chapters_done, cert.reached_level, cert.current_level, cert.test_level, cert.test_total,
                          cert.avg_score), (11, "A1", "A2", "A2", 310, 100))
        self.assertEqual(len(cert.detail["approved"]), 11)
        pdf = self.client.get(reverse("certificate_pdf", args=[cert.code]))
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.assertGreater(len(pdf.content), 3000)
        # verificación pública, sin sesión
        self.client.logout()
        r = self.client.get(reverse("certificate_verify", args=[cert.code]))
        self.assertContains(r, "Certificado válido")
        self.assertContains(r, "12.345.***-5")
        self.assertNotContains(r, "12.345.678-5")
        r = self.client.get(reverse("certificate_verify_form") + "?codigo=" + cert.code.replace("-", "").lower())
        self.assertContains(r, "Certificado válido")
        self.assertContains(self.client.get(reverse("certificate_verify", args=["ZZZZ-ZZZZ"])), "No encontrado")
        self.assertEqual(self.client.get(reverse("certificate_pdf", args=[cert.code])).status_code, 302)  # pide ingresar
        # el profesor lo anula
        self.client.login(username="profe", password=PWD)
        self.client.post(reverse("certificate_revoke", args=[cert.code]), {"motivo": "Prueba"})
        cert.refresh_from_db()
        self.assertTrue(cert.revoked)
        self.client.logout()
        self.assertContains(self.client.get(reverse("certificate_verify", args=[cert.code])), "ANULADO")
        self.client.login(username="profe", password=PWD)
        self.client.post(reverse("certificate_revoke", args=[cert.code]), {"accion": "restaurar"})
        cert.refresh_from_db()
        self.assertFalse(cert.revoked)

    def test_other_student_cannot_see_pdf(self):
        self.signup()
        user = get_user_model().objects.get(username="12345678-5")
        self.client.post(reverse("certificate"))
        cert = Certificate.objects.get(user=user)
        self.client.logout()
        self.signup(name="Otro Alumno", rut="11.111.111-1")
        self.assertEqual(self.client.get(reverse("certificate_pdf", args=[cert.code])).status_code, 404)

    def test_panel_filters_export_and_student_page(self):
        self.signup()
        a = get_user_model().objects.get(username="12345678-5")
        complete(a, "B01")
        self.client.logout()
        self.signup(name="Benjamín Díaz", rut="11.111.111-1", code="")
        self.client.logout()
        # un alumno no entra al panel
        self.client.login(username="12345678-5", password=PWD)
        self.assertEqual(self.client.get(reverse("panel")).status_code, 302)
        self.client.logout()
        self.client.login(username="profe", password=PWD)
        r = self.client.get(reverse("panel"))
        self.assertContains(r, "Camila Rojas Soto")
        self.assertContains(r, "Benjamín Díaz")
        r = self.client.get(reverse("panel") + f"?curso={self.course.pk}")
        self.assertContains(r, "Camila Rojas Soto")
        self.assertNotContains(r, "Benjamín Díaz")
        r = self.client.get(reverse("panel") + "?curso=sin")
        self.assertNotContains(r, "Camila Rojas Soto")
        r = self.client.get(reverse("panel") + "?q=12.345.678")
        self.assertContains(r, "Camila Rojas Soto")
        self.assertNotContains(r, "Benjamín Díaz")
        r = self.client.get(reverse("panel") + "?q=díaz")
        self.assertContains(r, "Benjamín Díaz")
        self.assertNotContains(r, "Camila Rojas Soto")
        csv = self.client.get(reverse("panel_export") + f"?curso={self.course.pk}").content.decode("utf-8-sig")
        lines = csv.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("Camila Rojas Soto;12.345.678-5;", lines[1])
        self.assertIn(";1;62;2;100;", lines[1])
        r = self.client.get(reverse("panel_student", args=[a.pk]))
        self.assertContains(r, "Hola: saludar y presentarte")
        self.assertContains(r, "aprobado")
        r = self.client.post(reverse("panel_courses"), {"name": "Taller docentes", "code": "", "description": "", "active": "on"})
        self.assertEqual(r.status_code, 302)
        r = self.client.get(reverse("panel_courses"))
        self.assertContains(r, "Taller docentes")
        self.assertContains(r, "/cuenta/registro/?curso=")
        self.assertTrue(re.search(r"Inglés 1° medio A", r.content.decode()))


class VideoCheckPanelTests(TestCase):
    def test_staff_only_and_lists_all_videos(self):
        from django.contrib.auth import get_user_model
        U = get_user_model()
        U.objects.create_user("alumno9", password="clave-segura-999")
        U.objects.create_user("profe9", password="clave-segura-999", is_staff=True)
        self.client.login(username="alumno9", password="clave-segura-999")
        self.assertNotEqual(self.client.get(reverse("panel_videos")).status_code, 200)
        self.client.login(username="profe9", password="clave-segura-999")
        r = self.client.get(reverse("panel_videos"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content.decode().count("data-vc "), 109)
        self.assertContains(r, 'data-id="rblYSKz_VnI"')
        self.assertContains(r, "Comenzar la revisión")
