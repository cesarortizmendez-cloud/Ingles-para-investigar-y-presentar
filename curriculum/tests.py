"""Pruebas de integración Django. Ejecutar con: python manage.py test

Recorren el corte vertical completo: importar contenido, perfil, diagnóstico,
catálogo, todas las lecciones de C01 y C11, actividades cerradas y abiertas,
grabación, rúbrica, repaso, confirmación diferida, portafolio, exportación y
eliminación de datos.
"""
import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from activities.models import Attempt
from assessment.models import RubricScore
from curriculum.models import ChapterProgress, ContentPackage
from curriculum.services import ContentError, import_directory, publish_version
from review.models import ReviewItem
from voice.models import Recording

STATIC = {"STORAGES": {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                       "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}}


@override_settings(**STATIC)
class VerticalSliceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        import_directory()
        cls.user = get_user_model().objects.create_user("ana", password="clave-segura-123")

    def setUp(self):
        self.client.login(username="ana", password="clave-segura-123")
        self.c11 = ContentPackage.objects.get(code="C11", is_current=True)
        self.c01 = ContentPackage.objects.get(code="C01", is_current=True)

    def post_activity(self, pkg, activity_id, data, next_url="/"):
        url = reverse("activity_submit", args=[pkg.pk, activity_id])
        return self.client.post(url, {"next": next_url, **data})

    # ---------------------------------------------------------------- páginas
    def test_pages_render(self):
        for name in ("home", "catalog", "review", "portfolio", "privacy", "profile", "diagnostic", "diagnostic_result"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        for pkg in (self.c01, self.c11):
            self.assertEqual(self.client.get(reverse("chapter", args=[pkg.code])).status_code, 200)
            for lsn in pkg.data["lessons"]:
                r = self.client.get(reverse("lesson", args=[pkg.code, lsn["id"]]))
                self.assertEqual(r.status_code, 200, lsn["id"])
            r = self.client.get(reverse("lesson", args=["C11", "C11.6"]) + "?variantes=todas")
            self.assertContains(r, "C11.6.a1t")
        dx = ContentPackage.objects.get(code="DX01")
        for lsn in dx.data["lessons"]:
            self.assertEqual(self.client.get(reverse("lesson", args=["DX01", lsn["id"]])).status_code, 200)

    def test_unavailable_chapter_is_404_not_filler(self):
        self.assertEqual(self.client.get(reverse("chapter", args=["C02"])).status_code, 404)
        self.assertContains(self.client.get(reverse("catalog")), "En preparación")

    def test_specialty_variant(self):
        p = self.user.profile
        p.specialty = "comercial"
        p.save()
        r = self.client.get(reverse("lesson", args=["C11", "C11.6"]))
        self.assertContains(r, "C11.6.a1c")
        self.assertNotContains(r, "C11.6.a1t")

    # ---------------------------------------------------------------- actividades
    def test_closed_activity_graded_and_scheduled(self):
        r = self.post_activity(self.c11, "C11.2.a1", {"num_rel": "15", "num_pp": "0,5"})
        self.assertEqual(r.status_code, 302)
        att = Attempt.objects.get(activity_id="C11.2.a1")
        self.assertTrue(att.correct)
        self.assertEqual(att.package_id, self.c11.pk)
        item = ReviewItem.objects.get(user=self.user, key="C11.2.a1")
        self.assertEqual(item.due, timezone.localdate() + timedelta(days=1))
        # abrir el capítulo agenda el léxico prioritario
        self.assertEqual(ReviewItem.objects.filter(user=self.user, kind="lexis", chapter_code="C11").count(), 12)

    def test_incomplete_submission_is_not_saved(self):
        self.post_activity(self.c11, "C11.1.a3", {"option": "b"})  # falta justificación
        self.assertFalse(Attempt.objects.filter(activity_id="C11.1.a3").exists())

    def test_helps_are_recorded(self):
        self.post_activity(self.c11, "C11.4.a1", {"text": "was associated with", "helps_csv": "hint,glossary,bogus"})
        att = Attempt.objects.get(activity_id="C11.4.a1")
        self.assertEqual(att.helps, ["glossary", "hint"])
        item = ReviewItem.objects.get(user=self.user, key="C11.4.a1")
        self.assertEqual(item.stage, 0)

    def test_ordering_requires_permutation(self):
        self.post_activity(self.c01, "C01.2.a3", {"pos_w1": "1", "pos_w2": "1", "pos_w3": "3", "pos_w4": "4", "pos_w5": "5"})
        self.assertFalse(Attempt.objects.filter(activity_id="C01.2.a3").exists())
        self.post_activity(self.c01, "C01.2.a3", {"pos_w1": "1", "pos_w2": "2", "pos_w3": "3", "pos_w4": "4", "pos_w5": "5"})
        self.assertTrue(Attempt.objects.get(activity_id="C01.2.a3").correct)

    def test_open_redirect_blocked(self):
        r = self.post_activity(self.c11, "C11.2.a1", {"num_rel": "15", "num_pp": "0.5"}, next_url="https://evil.example/")
        self.assertTrue(r["Location"].startswith("/capitulo/C11/leccion/C11.2/"))

    # ---------------------------------------------------------------- voz, rúbrica y cierre
    def _record(self, activity_id, transcript=""):
        audio = SimpleUploadedFile("g.webm", b"\x1aE\xdf\xa3fakeaudio", content_type="audio/webm")
        r = self.client.post(reverse("recording_upload"), {
            "audio": audio, "activity_id": activity_id, "package_id": self.c11.pk,
            "duration_s": "75", "transcript": transcript})
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()["id"]

    def test_full_chapter_cycle_to_consolidated(self):
        # comprobación: 5 ítems no vistos, todos correctos
        self.post_activity(self.c11, "C11.4.a3", {"option": "b"})
        self.post_activity(self.c11, "C11.4.a4", {"option": "b"})
        self.post_activity(self.c11, "C11.4.a5", {"gap_1": "while", "gap_2": "respectively", "gap_3": "suggest"})
        self.post_activity(self.c11, "C11.4.a6", {"num_rel": "25"})
        self.post_activity(self.c11, "C11.4.a7", {"text": "One limitation is"})
        # tarea integradora oral con grabación
        rec_id = self._record("C11.6.a1i", "Picking accuracy was 96.0% and 98.5%, a difference of 2.5 percentage points. "
                                           "This may suggest an association, but zones were not randomly assigned.")
        self.post_activity(self.c11, "C11.6.a1i", {"recording_id": str(rec_id), "transcript": "accuracy 96 and 98.5 percentage points may random"})
        final = Attempt.objects.get(activity_id="C11.6.a1i")
        self.assertEqual(final.status, "pendiente_rubrica")
        self.assertIsNone(final.score)
        self.assertEqual(Recording.objects.get(pk=rec_id).attempt_id, final.pk)
        self.assertEqual(self.client.get(reverse("recording_stream", args=[rec_id])).status_code, 200)

        url = reverse("rubric_form", args=[final.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(url, {"c_task": 3, "c_organization": 3, "c_intelligibility": 3, "c_resources": 3, "c_fluency": 3})
        rs = RubricScore.objects.get(attempt=final)
        self.assertEqual(rs.total, 75)
        self.assertEqual(rs.rater_kind, "autoevaluacion")

        self.client.get(reverse("chapter", args=["C11"]))
        prog = ChapterProgress.objects.get(user=self.user, chapter_code="C11")
        self.assertEqual(prog.last_state, "aprobado_provisional")
        # aún no se abre la confirmación diferida
        self.assertEqual(self.client.get(reverse("deferred", args=["C11"])).status_code, 302)

        # simular el paso de 8 días
        prog.provisional_on = timezone.localdate() - timedelta(days=8)
        prog.save()
        self.assertEqual(self.client.get(reverse("deferred", args=["C11"])).status_code, 200)
        self.post_activity(self.c11, "C11.D.a1", {"num_rel": "25", "num_hours": "0.2"})
        self.post_activity(self.c11, "C11.D.a2", {"option": "b"})
        self.post_activity(self.c11, "C11.D.a3", {"text": "was associated with"})
        self.post_activity(self.c11, "C11.D.a4", {"gap_1": "respectively", "gap_2": "however", "gap_3": "random"})
        self.client.get(reverse("chapter", args=["C11"]))
        prog.refresh_from_db()
        # 3 + 2/3 de 4 ítems = 0,917 ≥ 0,75
        self.assertEqual(prog.last_state, "consolidado")

    def test_no_mic_is_pending_evidence(self):
        self.post_activity(self.c11, "C11.5.a1", {"no_mic": "1"})
        att = Attempt.objects.get(activity_id="C11.5.a1")
        self.assertEqual(att.status, "pendiente_evidencia")

    def test_upload_rejects_non_audio(self):
        bad = SimpleUploadedFile("x.txt", b"hola", content_type="text/plain")
        r = self.client.post(reverse("recording_upload"), {"audio": bad, "activity_id": "C11.5.a1"})
        self.assertEqual(r.status_code, 400)

    def test_other_user_cannot_listen(self):
        rec_id = self._record("C11.5.a1")
        get_user_model().objects.create_user("otro", password="clave-segura-456")
        self.client.logout()
        self.client.login(username="otro", password="clave-segura-456")
        self.assertEqual(self.client.get(reverse("recording_stream", args=[rec_id])).status_code, 403)

    # ---------------------------------------------------------------- repaso
    def test_review_session_and_lexis(self):
        self.post_activity(self.c11, "C11.2.a1", {"num_rel": "15", "num_pp": "0.5"})
        ReviewItem.objects.filter(user=self.user).update(due=timezone.localdate())
        r = self.client.get(reverse("review"))
        self.assertEqual(r.status_code, 200)
        lx = ReviewItem.objects.get(user=self.user, key="lexis:C11-LX01")
        self.client.post(reverse("review_lexis", args=[lx.pk]), {"text": "was associated with"})
        lx.refresh_from_db()
        self.assertEqual(lx.stage, 1)
        self.assertEqual(lx.due, timezone.localdate() + timedelta(days=3))

    def test_review_hides_chapters_ahead_of_current(self):
        from unittest import mock
        from review.services import due_count
        # el alumno está en el capítulo 1 y solo revisó el C11 (más adelante): sus tarjetas esperan
        self.post_activity(self.c11, "C11.2.a1", {"num_rel": "15", "num_pp": "0.5"})
        ReviewItem.objects.filter(user=self.user).update(due=timezone.localdate())
        self.assertTrue(ReviewItem.objects.filter(user=self.user, chapter_code="C11").exists())
        r = self.client.get(reverse("review"))
        self.assertNotContains(r, "data-rv-card")
        self.assertEqual(due_count(self.user), 0)
        # cuando llega a ese capítulo, aparecen
        with mock.patch("review.services.hidden_chapters", return_value=set()):
            self.assertContains(self.client.get(reverse("review")), "data-rv-card")
            self.assertGreater(due_count(self.user), 0)

    def test_review_answer_json_is_educational(self):
        from unittest import mock
        self.post_activity(self.c11, "C11.2.a1", {"num_rel": "15", "num_pp": "0.5"})
        ReviewItem.objects.filter(user=self.user).update(due=timezone.localdate())
        with mock.patch("review.services.hidden_chapters", return_value=set()):
            r = self.client.get(reverse("review"))
        self.assertContains(r, "data-rv-card")
        self.assertContains(r, "js/review.js")
        lx = ReviewItem.objects.get(user=self.user, key="lexis:C11-LX01")
        # incorrecta: la explicación trae la forma correcta marcada, el ejemplo y pide escribirla una vez
        r = self.client.post(reverse("review_answer", args=[lx.pk]), {"text": "was asociated whit"})
        data = r.json()
        self.assertTrue(data["ok"]); self.assertFalse(data["correct"])
        self.assertIn("Respuesta correcta", data["html"])
        self.assertIn("<ins>", data["html"])
        self.assertEqual(data["copy"], "was associated with")
        self.assertTrue(data["say"])
        lx.refresh_from_db()
        self.assertEqual(lx.due, timezone.localdate() + timedelta(days=1))
        # vacía: no cuenta como intento
        r = self.client.post(reverse("review_answer", args=[lx.pk]), {"text": "  "})
        self.assertFalse(r.json()["ok"])
        # actividad del capítulo: también responde en JSON y queda registrada como repaso
        act = ReviewItem.objects.get(user=self.user, key="C11.2.a1")
        r = self.client.post(reverse("review_answer", args=[act.pk]), {"num_rel": "15", "num_pp": "0.5"})
        self.assertTrue(r.json()["ok"])
        self.assertTrue(Attempt.objects.filter(activity_id="C11.2.a1", source="repaso").exists())

    # ---------------------------------------------------------------- diagnóstico
    def test_diagnostic_result(self):
        dx = ContentPackage.objects.get(code="DX01")
        for aid, data in [("DX01.1.a1", {"option": "b"}), ("DX01.1.a3", {"option": "b"}),
                          ("DX01.1.a4", {"option": "b"}), ("DX01.1.a5", {"option": "b"})]:
            self.client.post(reverse("activity_submit", args=[dx.pk, aid]), data)
        self.client.post(reverse("diagnostic_compute"))
        r = self.client.get(reverse("diagnostic_result"))
        self.assertContains(r, "B1+ o superior")
        self.assertContains(r, "insuficiente")
        self.assertTrue(Attempt.objects.filter(source="diagnostico").exists())

    # ---------------------------------------------------------------- control del usuario
    def test_export_and_delete(self):
        self._record("C11.5.a1")
        r = self.client.get(reverse("portfolio_export"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("recordings", r.json())
        self.client.post(reverse("delete_recordings"), {"confirm": "ELIMINAR"})
        self.assertFalse(Recording.objects.filter(user=self.user).exists())
        self.client.post(reverse("delete_account"), {"confirm": "ELIMINAR MI CUENTA"})
        self.assertFalse(get_user_model().objects.filter(username="ana").exists())


class ContentVersioningTests(TestCase):
    def test_editing_requires_new_version_and_keeps_old(self):
        import_directory()
        pkg = ContentPackage.objects.get(code="C11", is_current=True)
        user = get_user_model().objects.create_user("u", password="x-clave-123456")
        Attempt.objects.create(user=user, package=pkg, chapter_code="C11", activity_id="C11.2.a1",
                               activity_type="numeric", status="corregido", score=1.0)
        data = dict(pkg.data)
        data["title"] = "Título cambiado"
        with self.assertRaises(ContentError):
            publish_version(data)  # misma versión, otro contenido
        data["version"] = "1.0.1"
        new, created = publish_version(data)
        self.assertTrue(created)
        self.assertTrue(new.is_current)
        pkg.refresh_from_db()
        self.assertFalse(pkg.is_current)
        self.assertEqual(Attempt.objects.get(activity_id="C11.2.a1").package_id, pkg.pk)

    def test_invalid_content_is_rejected(self):
        import_directory()
        data = dict(ContentPackage.objects.get(code="C11", is_current=True).data)
        data["objectives"] = []
        data["version"] = "9.9.9"
        with self.assertRaises(ContentError):
            publish_version(data)


def _complete(user, code, score=1.0):
    """Registra un intento correcto en cada ejercicio de un capítulo (para simular avance)."""
    pkg = ContentPackage.objects.get(code=code, is_current=True)
    for lsn in pkg.data["lessons"]:
        for a in lsn["activities"]:
            Attempt.objects.create(user=user, package=pkg, chapter_code=code, lesson_id=lsn["id"],
                                   activity_id=a["id"], activity_type=a["type"], status="corregido", score=score,
                                   correct=score >= 0.7, response={"text": "x"})
    # vocabulario pronunciado con nota 100 (cuenta para el avance desde que la pronunciación es requisito)
    from curriculum import course_map
    from curriculum.models import PronunciationScore
    for words in course_map.vocab_words(pkg).values():
        for w in words:
            PronunciationScore.objects.update_or_create(user=user, chapter_code=code, text=w, defaults={"best": 100})
    return pkg


@override_settings(**STATIC)
class ChapterTests(TestCase):
    """Vozly: niveles A1 → C1 con capítulos con nombre, sin días ni calendario."""

    @classmethod
    def setUpTestData(cls):
        import_directory()
        cls.user = get_user_model().objects.create_user("eva", password="clave-segura-789")

    def setUp(self):
        self.client.login(username="eva", password="clave-segura-789")

    def test_menu_has_levels_and_named_chapters(self):
        self.assertEqual(ContentPackage.objects.filter(kind="day", is_current=True).count(), 60)
        r = self.client.get(reverse("catalog"))
        for txt in ("Nivel A1 · Principiante", "Nivel A2 · Elemental", "Nivel B1 · Intermedio",
                    "Nivel B2 · Intermedio alto", "Nivel C1 · Avanzado", "En preparación",
                    "Hola: saludar y presentarte", "Tu presentación final", "Identidad académica",
                    "Comenzar: capítulo 1 · Hola"):
            self.assertContains(r, txt)
        html = r.content.decode()
        self.assertEqual(html.count('class="cm-item'), 62)
        for bad in ("Día ", "40 días", "20 días", "calendario", "Plan 40", "Base 20"):
            self.assertNotIn(bad, html)
        self.assertRedirects(self.client.get("/ruta/"), reverse("catalog"), fetch_redirect_response=False)

    def test_chapter_pages_and_lessons(self):
        for code in ("B01", "B20", "D07", "D40", "C01", "C11"):
            r = self.client.get(reverse("chapter", args=[code]))
            self.assertEqual(r.status_code, 200, code)
            self.assertContains(r, "Paso a paso")
            self.assertNotContains(r, "Día ")
        r = self.client.get(reverse("chapter", args=["B03"]))
        self.assertContains(r, "Países, nacionalidades e idiomas")
        self.assertContains(r, "capítulo 3 de 10 del nivel")
        self.assertContains(r, reverse("chapter", args=["B04"]))
        r = self.client.get(reverse("chapter", args=["B20"]))
        self.assertContains(r, "Repaso final del nivel A2")
        self.assertContains(r, reverse("chapter", args=["D01"]))   # el capítulo siguiente sigue el orden del menú
        for n in (1, 15, 21, 40):
            pkg = ContentPackage.objects.get(code=f"D{n:02d}", is_current=True)
            for lsn in pkg.data["lessons"]:
                r = self.client.get(reverse("lesson", args=[pkg.code, lsn["id"]]))
                self.assertEqual(r.status_code, 200, lsn["id"])
                self.assertNotContains(r, "del día")
        r = self.client.get(reverse("lesson", args=["D15", "D15.2"]))
        self.assertContains(r, "is measured")
        r = self.client.get(reverse("lesson", args=["D15", "D15.6"]))
        self.assertContains(r, "Terminar: volver al capítulo 36")
        self.assertEqual(self.client.get(reverse("chapter", args=["C05"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("chapter", args=["DX01"])).status_code, 404)

    def test_every_chapter_has_two_songs_with_verified_videos(self):
        import json
        from pathlib import Path
        from django.conf import settings
        from curriculum import songs
        root = Path(settings.BASE_DIR)
        verified = {line.rsplit("|", 1)[1] for line in (root / "tools/canciones/verified_ids.txt")
                    .read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")}
        order = [c for lv in json.loads((root / "content/niveles.json").read_text(encoding="utf-8"))["levels"]
                 for c in lv["chapters"]]
        videos = []
        for code in order:
            ss = songs.for_chapter(code)
            self.assertEqual(len(ss), 2, code)
            for s in ss:
                if s["kind"] == "clasico":
                    self.assertIn(s["youtube"], verified, s["title"])
                    videos.append(s["youtube"])
                    self.assertTrue(s["words"] and s["grammar"] and s["task"])
                    self.assertIn(s["captions"], ("M", "A", "N"))
                else:
                    self.assertTrue(all(l["en"] and l["es"] for l in s["lines"]), s["title"])
                    for c in s["cloze"]:
                        self.assertEqual(c["before"] + c["answer"] + c["after"], s["lines"][c["line"]]["en"])
        self.assertEqual(len(videos), len(set(videos)))   # ningún video repetido
        for code in order:   # la primera es siempre un clásico con video
            kinds = [s["kind"] for s in songs.for_chapter(code)]
            self.assertEqual(kinds[0], "clasico", code)

    def test_translator_in_every_page(self):
        for url in (reverse("home"), reverse("chapter", args=["B01"])):
            r = self.client.get(url)
            self.assertContains(r, "data-trx-open")
            self.assertContains(r, "data-trx-say-out")
            self.assertContains(r, "js/translator.js")
            self.assertContains(r, "data-setx-open")
            self.assertContains(r, "js/settings.js")

    def test_public_home_has_no_tools(self):
        self.client.logout()
        r = self.client.get(reverse("home"))
        self.assertNotContains(r, "data-trx-open")
        self.assertNotContains(r, "data-setx-open")
        self.assertNotContains(r, "js/translator.js")

    def test_chapter_page_shows_songs(self):
        r = self.client.get(reverse("chapter", args=["B01"]))
        self.assertContains(r, "Canciones del capítulo")
        self.assertContains(r, "Hello, Goodbye")
        self.assertContains(r, "https://www.youtube-nocookie.com/embed/rblYSKz_VnI")
        self.assertContains(r, "https://www.youtube.com/watch?v=rblYSKz_VnI")
        self.assertContains(r, "https://www.musixmatch.com/search?query=")
        self.assertContains(r, "Toda la letra")
        self.assertContains(r, "Are you sleeping, are you sleeping,")
        self.assertContains(r, "¿hermano Juan, hermano Juan?")
        self.assertContains(r, 'data-answer="sleeping"')
        self.assertContains(r, "js/songs.js")
        self.assertNotContains(r, "<iframe")   # el video se carga solo al hacer clic
        self.assertContains(r, "Letra en subtítulos:")
        self.assertContains(r, 'data-cc="es"')
        r = self.client.get(reverse("chapter", args=["B12"]))   # ABBA: video oficial con la letra en pantalla
        self.assertContains(r, 'data-lyric="Zqcf1r1zBxc"')
        self.assertContains(r, "Con la letra en pantalla")
        r = self.client.get(reverse("chapter", args=["D40"]))
        self.assertContains(r, "We Are the Champions")
        self.assertContains(r, "Hall of Fame")
        self.assertNotContains(r, "Tradicional · letra y traducción")

    def test_old_day_urls_redirect_to_chapters(self):
        self.assertRedirects(self.client.get("/plan/dia/5/"), reverse("chapter", args=["D05"]), fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/plan/base20/dia/3/"), reverse("chapter", args=["B03"]), fetch_redirect_response=False)
        self.assertEqual(self.client.get("/plan/").status_code, 302)
        self.assertEqual(self.client.get("/plan/dia/41/").status_code, 404)

    def test_every_grammar_lesson_has_a_collapsible_guide(self):
        capsules = 0
        for pkg in ContentPackage.objects.filter(is_current=True, kind__in=["day", "chapter"]):
            for r in pkg.data["resources"]:
                if r["type"] == "capsule":
                    capsules += 1
                    g = r.get("guide") or {}
                    self.assertTrue(g.get("idea"), pkg.code)
                    titles = [s["title"] for s in g["sections"]]
                    self.assertGreaterEqual(len(titles), 4, pkg.code)
                    kinds = {b["type"] for s in g["sections"] for b in s["blocks"]}
                    self.assertTrue({"table", "err", "quiz"} <= kinds, pkg.code)
        self.assertEqual(capsules, 52)
        page = self.client.get(reverse("lesson", args=["B01", "B01.2"]))
        for txt in ("data-guide", "La idea", "Abrir todas", "Cerrar todas", "Errores típicos",
                    "Compruébalo tú", "guide-part", "I have 35 years."):
            self.assertContains(page, txt)
        page = self.client.get(reverse("lesson", args=["C11", "C11.2"]))
        self.assertContains(page, "percentage points")
        self.assertContains(page, "guide-part")

    def test_writing_is_reviewed_in_place_without_word_limit(self):
        pkg = ContentPackage.objects.get(code="B01", is_current=True)
        url = reverse("activity_submit", args=[pkg.pk, "B01.2.a5"])
        d = self.client.post(url, {"text": "hello. Mi name is Eva and i have 30 years"}, HTTP_X_REQUESTED_WITH="fetch").json()
        self.assertTrue(d["ok"]); self.assertFalse(d["correct"])
        for txt in ("Requisitos de la tarea", "wr-mark", "I am 30 years old", "español", "mayúscula"):
            self.assertIn(txt, d["review_html"])
        d = self.client.post(url, {"text": "Hello. My name is Eva. I am from Chile."}, HTTP_X_REQUESTED_WITH="fetch").json()
        self.assertTrue(d["correct"]); self.assertEqual(d["score"], 1.0); self.assertEqual(d["tries"], 2)
        self.assertIn("No se detectaron errores", d["review_html"])
        page = self.client.get(reverse("lesson", args=["B01", "B01.2"]))
        self.assertContains(page, "Cumple todos los requisitos")
        self.assertContains(page, "Hello. My name is Eva. I am from Chile.</textarea>")
        self.assertNotContains(page, "meta 10")

    def test_cloze_answers_in_place_with_unlimited_attempts(self):
        pkg = ContentPackage.objects.get(code="B01", is_current=True)
        act = next(a for l in pkg.data["lessons"] for a in l["activities"] if a["type"] == "cloze")
        keys = list(act["gaps"])
        good = {f"gap_{k}": act["gaps"][k]["accept"][0] for k in keys}
        half = dict(good); half[f"gap_{keys[0]}"] = "wrongword"
        url = reverse("activity_submit", args=[pkg.pk, act["id"]])
        d = self.client.post(url, half, HTTP_X_REQUESTED_WITH="fetch").json()
        self.assertTrue(d["ok"]); self.assertFalse(d["correct"])
        self.assertIs(d["gaps"][keys[0]], False); self.assertIs(d["gaps"][keys[1]], True)
        self.assertIn("escribiste «wrongword»", d["feedback"][0])
        d = self.client.post(url, good, HTTP_X_REQUESTED_WITH="fetch").json()
        self.assertTrue(d["correct"]); self.assertEqual(d["tries"], 2)
        self.assertLess(d["first_score"], 1)                   # el puntaje que cuenta es el del primer intento
        page = self.client.get(reverse("lesson", args=["B01", "B01.1"]))
        self.assertContains(page, "ejercicio completado")
        self.assertContains(page, "gap-ok")
        self.assertNotContains(page, "(1)")

    def test_vocabulary_counts_only_with_good_pronunciation(self):
        from curriculum import course_map
        from curriculum.models import PronunciationScore
        pkg = ContentPackage.objects.get(code="B01", is_current=True)
        words = [w for ws in course_map.vocab_words(pkg).values() for w in ws]
        self.assertTrue(words)
        _complete(self.user, "B01")
        PronunciationScore.objects.filter(user=self.user).delete()      # ejercicios hechos, vocabulario sin pronunciar
        self.assertFalse(course_map.progress_all(self.user)["B01"]["done"])
        url = reverse("pron_record")
        r = self.client.post(url, {"chapter": "B01", "text": words[0], "score": "72"}).json()
        self.assertTrue(r["ok"]); self.assertFalse(r["passed"]); self.assertEqual(r["threshold"], 80)
        self.client.post(url, {"chapter": "B01", "text": words[0], "score": "60"})   # guarda la mejor, no la última
        self.assertEqual(PronunciationScore.objects.get(user=self.user, text=words[0]).best, 72)
        self.assertEqual(self.client.post(url, {"chapter": "B01", "text": "not a word", "score": "99"}).status_code, 400)
        for w in words:
            self.client.post(url, {"chapter": "B01", "text": w, "score": "85"})
        self.assertTrue(course_map.progress_all(self.user)["B01"]["done"])
        # si el alumno sube la exigencia a 90, esas palabras ya no bastan
        self.assertEqual(self.client.post(reverse("pron_threshold"), {"value": "90"}).json()["threshold"], 90)
        prog = course_map.progress_all(self.user)["B01"]
        self.assertFalse(prog["done"]); self.assertEqual(prog["pron"]["passed"], 0)
        # modo sin micrófono: no se exige
        prof = self.user.profile; prof.no_mic_mode = True; prof.save()
        self.assertTrue(course_map.progress_all(self.user)["B01"]["done"])
        page = self.client.get(reverse("lesson", args=["B01", "B01.1"]))
        self.assertContains(page, "pron-state")

    def test_progress_and_score(self):
        from curriculum import course_map
        pkg = ContentPackage.objects.get(code="D01", is_current=True)
        act = next(a for a in pkg.data["lessons"][0]["activities"] if a["type"] == "short_text")
        self.client.get(reverse("lesson", args=["D01", "D01.1"]))
        self.assertEqual(ReviewItem.objects.filter(user=self.user, kind="lexis", chapter_code="D01").count(), 12)
        self.client.post(reverse("activity_submit", args=[pkg.pk, act["id"]]), {"text": act["accept"][0]})
        self.assertTrue(Attempt.objects.get(activity_id=act["id"]).correct)
        self.assertContains(self.client.get(reverse("chapter", args=["D01"])), "1 de ")
        _complete(self.user, "B01")
        _complete(self.user, "B02", score=0.5)   # todo respondido, pero con 50 %: no se aprueba
        ov = course_map.overview(self.user)
        a1 = ov["levels"][0]
        self.assertEqual((a1["code"], a1["done"], a1["count"]), ("A1", 1, 10))
        self.assertEqual(ov["done"], 1)
        self.assertIsNone(ov["reached"])
        self.assertEqual(ov["next"]["code"], "B02")       # sigue el que está en curso
        for c in [f"B{i:02d}" for i in range(3, 11)]:
            _complete(self.user, c)
        ov = course_map.overview(self.user)
        self.assertIsNone(ov["reached"])                  # cuenta el primer intento: B02 sigue sin aprobar
        self.assertEqual(ov["next"]["code"], "B02")
        Attempt.objects.filter(user=self.user, chapter_code="B02").delete()
        _complete(self.user, "B02")
        ov = course_map.overview(self.user)
        self.assertEqual(ov["reached"], "A1")
        self.assertEqual(ov["next"]["code"], "B11")
        home = self.client.get(reverse("home"))
        self.assertContains(home, "Abrir el capítulo 11")
        self.assertContains(self.client.get(reverse("portfolio")), "Capítulo 1 · Hola")
        self.assertContains(self.client.get(reverse("review")), "capítulo 11")

    def test_sections_link_without_broken_links(self):
        _complete(self.user, "B01")
        pages = {"home": reverse("home"), "capitulos": reverse("catalog"), "repaso": reverse("review"),
                 "diag": reverse("diagnostic"), "diag_res": reverse("diagnostic_result"), "nivel": reverse("level_index"),
                 "portafolio": reverse("portfolio"), "perfil": reverse("profile"), "certificado": reverse("certificate")}
        for name, url in pages.items():
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, name)
            body = r.content.decode()
            self.assertNotIn("plan de 40", body.lower(), name)
            self.assertNotIn("Plan 40", body, name)
            for link in set(re.findall(r'href="(/(?:capitulo|capitulos|repaso|evaluacion|portafolio|nivel|diagnostico|certificado)[^"#]*)', body)):
                if link.endswith("/pdf/"):
                    continue
                self.assertLess(self.client.get(link).status_code, 400, f"{name} → {link}")
            self.assertNotContains(r, "data-avatar")


@override_settings(**STATIC)
class PronunciationTests(TestCase):
    """Botón «Pronunciar» con nota 0–100 en palabras, oraciones, ejemplos de gramática y frase del día."""

    @classmethod
    def setUpTestData(cls):
        import_directory()
        cls.user = get_user_model().objects.create_user("pia", password="clave-segura-321")

    def test_speak_buttons_on_word_cards(self):
        self.client.login(username="pia", password="clave-segura-321")
        pkg = ContentPackage.objects.get(code="B01", is_current=True)
        lsn = pkg.data["lessons"][0]
        html = self.client.get(reverse("lesson", args=["B01", lsn["id"]])).content.decode()
        self.assertIn("js/pronounce.js", html)
        self.assertIn('data-speak data-text="hello"', html)
        self.assertIn('data-speak data-text="Hello, I am Tomás."', html)
        self.assertIn("¿Cómo funciona la nota de pronunciación?", html)
        self.assertGreaterEqual(html.count("data-speak-start"), 24)   # 12 palabras + 12 oraciones

    def test_phrase_of_day_and_grammar_examples(self):
        self.client.login(username="pia", password="clave-segura-321")
        html = self.client.get(reverse("chapter", args=["B01"])).content.decode()
        self.assertIn("data-speak-start", html)
        pkg = ContentPackage.objects.get(code="B01", is_current=True)
        gram = next(l for l in pkg.data["lessons"] if l["kind"] == "gramatica")
        html = self.client.get(reverse("lesson", args=["B01", gram["id"]])).content.decode()
        self.assertIn('data-speak data-text="I am an engineer."', html)          # ejemplos de la guía
        self.assertIn('data-speak data-text="Hello, I&#x27;m Tomás. I&#x27;m an engineer from Chile."', html)


@override_settings(**STATIC)
class DialogueVoicesTests(TestCase):
    """Diálogos con una voz por personaje: los turnos llegan al reproductor."""

    @classmethod
    def setUpTestData(cls):
        import_directory()
        cls.user = get_user_model().objects.create_user("teo", password="clave-segura-321")

    def test_listening_dialogue_has_turns(self):
        self.client.login(username="teo", password="clave-segura-321")
        html = self.client.get(reverse("lesson", args=["B01", "B01.3"])).content.decode()
        self.assertIn("data-turns=", html)
        self.assertIn("&quot;speaker&quot;: &quot;Linda&quot;, &quot;gender&quot;: &quot;f&quot;", html)
        self.assertIn("&quot;speaker&quot;: &quot;Tomás&quot;, &quot;gender&quot;: &quot;m&quot;", html)
        self.assertIn("una voz por personaje", html)

    def test_monologue_has_gender(self):
        self.client.login(username="teo", password="clave-segura-321")
        html = self.client.get(reverse("lesson", args=["D01", "D01.3"])).content.decode()
        self.assertIn('data-gender="f"', html)   # Ana
        html = self.client.get(reverse("lesson", args=["D02", "D02.3"])).content.decode()
        self.assertIn('data-gender="m"', html)   # Mark


@override_settings(**STATIC)
class LevelTestsTests(TestCase):
    """Escala MCER/TOEIC: prueba de ubicación, pruebas de salida, resultados e integración con la app."""

    @classmethod
    def setUpTestData(cls):
        import_directory()
        cls.user = get_user_model().objects.create_user("lia", password="clave-segura-321")

    def setUp(self):
        self.client.login(username="lia", password="clave-segura-321")

    def _take(self, slug, correct=True):
        from assessment.levels_service import load_bank
        html = self.client.get(reverse("level_test", args=[slug])).content.decode()
        ids = re.search(r'name="items" value="([^"]+)"', html).group(1).split(",")
        by = load_bank()["by_id"]
        data = {"items": ",".join(ids)}
        for i in ids:
            data[f"q-{i}"] = str(by[i]["answer"] if correct else (by[i]["answer"] + 1) % len(by[i]["options"]))
        r = self.client.post(reverse("level_test", args=[slug]), data)
        self.assertEqual(r.status_code, 302)
        return r, ids

    def test_level_page_and_scale(self):
        r = self.client.get(reverse("level_index"))
        self.assertContains(r, "Hacer la prueba de ubicación")
        for txt in ("945 – 990", "785 – 940", "Intermedio alto", "Nivel A1 · Principiante", "Nivel B2 · Intermedio alto",
                    "Prueba de nivel B2"):
            self.assertContains(r, txt)
        self.assertContains(self.client.get(reverse("home")), "Hacer la prueba de ubicación")

    def test_placement_all_correct_is_c1(self):
        r, ids = self._take("ubicacion", correct=True)
        self.assertEqual(len(ids), 30)
        from assessment.models import LevelResult
        res = LevelResult.objects.get(user=self.user)
        self.assertEqual((res.level, res.listening, res.reading), ("C1", 495, 495))
        page = self.client.get(r["Location"])
        self.assertContains(page, "Revisión de cada pregunta")
        self.assertContains(page, "990")
        home = self.client.get(reverse("home")).content.decode()
        self.assertIn('<span class="lvl-badge lvl-c1">C1</span> <small>990/990</small>', home)
        self.assertIn("Nivel B2", home)          # C1 aún en preparación: se recomienda B2

    def test_placement_all_wrong_and_recommendation(self):
        r, _ = self._take("ubicacion", correct=False)
        page = self.client.get(r["Location"])
        self.assertContains(page, "Inferior a A1")
        self.assertContains(page, "Nivel A1 · Principiante")
        self.assertContains(page, reverse("catalog") + "#nivel-A1")

    def test_exit_test_reaches_target_and_avoids_repeats(self):
        _, first = self._take("salida-base20", correct=True)
        from assessment.models import LevelResult
        res = LevelResult.objects.get(user=self.user, test="salida-base20")
        self.assertEqual(res.level, "B1")                    # tope: no puede dar B2 sin preguntas B2
        self.assertLessEqual(res.listening, 395)
        page = self.client.get(reverse("level_result", args=[res.pk]))
        self.assertContains(page, "Alcanzaste la meta de esta prueba")
        html = self.client.get(reverse("level_test", args=["salida-base20"])).content.decode()
        second = re.search(r'name="items" value="([^"]+)"', html).group(1).split(",")
        self.assertLess(len(set(first) & set(second)), len(first))   # prioriza preguntas no vistas

    def test_listening_has_voices_and_play_limit(self):
        html = self.client.get(reverse("level_test", args=["ubicacion"])).content.decode()
        self.assertIn('data-max-plays="2"', html)
        self.assertIn("&quot;gender&quot;: &quot;f&quot;", html)
        self.assertIn('class="blank"', html)

    def test_other_users_result_is_private(self):
        self._take("ubicacion")
        from assessment.models import LevelResult
        res = LevelResult.objects.get(user=self.user)
        other = get_user_model().objects.create_user("otro", password="clave-segura-321")
        self.client.logout()
        self.client.login(username="otro", password="clave-segura-321")
        self.assertEqual(self.client.get(reverse("level_result", args=[res.pk])).status_code, 404)
