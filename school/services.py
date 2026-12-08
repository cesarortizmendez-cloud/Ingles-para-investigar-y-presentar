"""Avance de alumnos para el panel del profesor y los certificados."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.db.models import Max, Q

from accounts.models import Profile
from assessment.models import LevelResult
from curriculum import course_map
from curriculum.services import current_packages
from learning_core import levels as L
from learning_core import rut as R

from .models import Certificate, new_certificate_code


def _recommended(test) -> str | None:
    if not test:
        return None
    rec = L.recommend(test.level)
    return (rec["plan"] if rec["plan"]["available"] else rec["fallback"])["slug"]


def students(course=None, query: str = "", only_students: bool = True):
    """Usuarios (con su perfil) filtrados por curso y por RUT o nombre."""
    users = get_user_model().objects.select_related("profile", "profile__course").order_by(
        "profile__full_name", "last_name", "first_name", "username")
    if only_students:
        users = users.filter(is_staff=False)
    if course == "sin":
        users = users.filter(profile__course__isnull=True)
    elif course:
        users = users.filter(profile__course=course)
    q = (query or "").strip()
    if q:
        cond = (Q(profile__full_name__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
                | Q(username__icontains=q) | Q(email__icontains=q))
        digits = "".join(ch for ch in q if ch.isdigit() or ch in "kK")
        if len(digits) >= 4:
            cond |= Q(profile__rut__icontains=digits.rstrip("kK")[:8])
        users = users.filter(cond)
    return users


def rows(users) -> list[dict]:
    """Una fila por alumno con avance, puntaje, nivel y último certificado (pocas consultas)."""
    users = list(users)
    ids = [u.pk for u in users]
    packages = current_packages()
    attempts = course_map._attempts_by_user_chapter(ids)
    pron = course_map.pron_context(ids)
    tests = {}
    for r in LevelResult.objects.filter(user_id__in=ids).order_by("-created_at"):
        tests.setdefault(r.user_id, r)
    certs = {}
    for c in Certificate.objects.filter(user_id__in=ids).order_by("-issued_at"):
        certs.setdefault(c.user_id, c)
    last = dict(get_user_model().objects.filter(pk__in=ids).annotate(m=Max("attempts__created_at"))
                .values_list("pk", "m")) if ids else {}
    out = []
    for u in users:
        by_ch = attempts.get(u.pk, {})
        progress = {c: course_map.chapter_progress(packages[c], by_ch.get(c, []), course_map._pron_for(pron.get(u.pk), c))
                    for c in course_map.load_map()["order"] if c in packages}
        test = tests.get(u.pk)
        ov = course_map.overview_from_progress(progress, packages, _recommended(test))
        prof = getattr(u, "profile", None)
        out.append({"user": u, "profile": prof, "name": prof.name if prof else u.get_username(),
                    "rut": R.pretty(prof.rut) if prof and prof.rut else "", "course": prof.course if prof else None,
                    "ov": ov, "test": test, "cert": certs.get(u.pk), "last": last.get(u.pk)})
    return out


def snapshot(user) -> dict:
    """Datos del certificado: avance por nivel, puntaje de ejercicios y última prueba de nivel."""
    from assessment.levels_service import get_test
    profile = Profile.objects.select_related("course").get(user=user)
    ov = course_map.overview(user)
    test = ov["test"]
    levels = [{"code": lv["code"], "name": lv["name"], "done": lv["done"], "count": lv["count"], "avg": lv["avg"],
               "complete": lv["complete"]} for lv in ov["levels"]]
    approved = [{"n": c["n"], "title": c["title"], "level": c["level"], "score": c["score"]}
                for lv in ov["levels"] for c in lv["chapters"] if c["state"] == "aprobado"]
    return {
        "full_name": profile.name, "rut": profile.rut or "",
        "course_name": profile.course.name if profile.course else "",
        "course_code": profile.course.code if profile.course else "",
        "reached_level": ov["reached"] or "", "current_level": ov["current"]["code"] if ov["current"] else "",
        "chapters_done": ov["done"], "chapters_total": ov["count"], "progress_pct": ov["pct"],
        "avg_score": ov["avg"],
        "test_name": (get_test(test.test) or {}).get("title", "") if test else "",
        "test_level": test.level if test else "", "test_total": test.total if test else None,
        "test_listening": test.listening if test else None, "test_reading": test.reading if test else None,
        "test_date": test.created_at if test else None,
        "detail": {"levels": levels, "approved": approved},
    }


def issue(user) -> Certificate:
    return Certificate.objects.create(code=new_certificate_code(), user=user, **snapshot(user))


def level_label(code: str) -> str:
    return L.BY_CODE[code]["label"] if code in L.BY_CODE else ""
