import csv

from django import forms
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import get_profile
from assessment.models import LevelResult
from curriculum import course_map
from learning_core import levels as L
from learning_core import rut as R

from . import pdf, services
from .models import Certificate, Course


def _verify_url(request, code: str) -> str:
    return request.build_absolute_uri(reverse("certificate_verify", args=[code]))


# ------------------------------------------------------------------ alumno

@login_required
def certificate(request):
    """Mi certificado: vista previa con el avance actual, emitir el PDF y certificados anteriores."""
    if request.method == "POST":
        profile = get_profile(request.user)
        if not profile.full_name:
            messages.warning(request, "Antes de emitir el certificado, escribe tu nombre completo en tu perfil.")
            return redirect("profile")
        cert = services.issue(request.user)
        messages.success(request, f"Certificado emitido con el código {cert.code}.")
        return redirect("certificate_pdf", code=cert.code)
    snap = services.snapshot(request.user)
    profile = get_profile(request.user)
    return render(request, "school/certificate.html", {
        "snap": snap, "profile": profile, "rut": R.pretty(snap["rut"]),
        "reached_label": services.level_label(snap["reached_level"]),
        "certificates": request.user.certificates.all(),
    })


@login_required
def certificate_pdf(request, code):
    cert = get_object_or_404(Certificate, code=code)
    if cert.user_id != request.user.id and not request.user.is_staff:
        raise Http404()
    body = pdf.render(cert, _verify_url(request, cert.code))
    resp = HttpResponse(body, content_type="application/pdf")
    name = "".join(ch for ch in cert.full_name if ch.isalnum() or ch == " ").strip().replace(" ", "_") or "alumno"
    disposition = "attachment" if request.GET.get("descargar") else "inline"
    resp["Content-Disposition"] = f'{disposition}; filename="certificado_{name}_{cert.code}.pdf"'
    return resp


def certificate_verify(request, code=None):
    """Verificación pública (sin cuenta): ¿el certificado existe y está vigente?"""
    code = (code or request.GET.get("codigo") or "").strip().upper()
    cert = None
    if code:
        if "-" not in code and len(code) == 8:
            code = f"{code[:4]}-{code[4:]}"
        cert = Certificate.objects.filter(code=code).first()
    return render(request, "school/verify.html", {
        "code": code, "cert": cert, "rut_masked": R.masked(cert.rut) if cert and cert.rut else "",
        "reached_label": services.level_label(cert.reached_level) if cert else "",
    })


# ------------------------------------------------------------------ panel del profesor / administrador

def _filters(request):
    course_param = request.GET.get("curso", "")
    course = None
    if course_param == "sin":
        course = "sin"
    elif course_param.isdigit():
        course = Course.objects.filter(pk=int(course_param)).first()
    return course, request.GET.get("q", "").strip(), request.GET.get("nivel", "")


def _filtered_rows(request):
    course, q, level = _filters(request)
    rows = services.rows(services.students(course, q))
    if level == "ninguno":
        rows = [r for r in rows if not r["ov"]["reached"]]
    elif level in L.BY_CODE:
        rows = [r for r in rows if r["ov"]["reached"] == level or (r["test"] and r["test"].level == level)]
    order = request.GET.get("orden", "nombre")
    if order == "avance":
        rows.sort(key=lambda r: (-r["ov"]["pct"], r["name"].lower()))
    elif order == "puntaje":
        rows.sort(key=lambda r: (-(r["ov"]["avg"] or -1), r["name"].lower()))
    elif order == "actividad":
        rows.sort(key=lambda r: (r["last"] is None, -(r["last"].timestamp() if r["last"] else 0)))
    return course, q, level, order, rows


@staff_member_required
def panel(request):
    course, q, level, order, rows = _filtered_rows(request)
    done = [r["ov"]["pct"] for r in rows]
    avgs = [r["ov"]["avg"] for r in rows if r["ov"]["avg"] is not None]
    return render(request, "school/panel.html", {
        "rows": rows, "courses": Course.objects.all(), "course": course, "q": q, "level": level, "order": order,
        "levels": [lv for lv in L.LEVELS if lv["code"] != "PRE"],
        "summary": {"n": len(rows), "pct": round(sum(done) / len(done)) if done else 0,
                    "avg": round(sum(avgs) / len(avgs)) if avgs else None,
                    "active": sum(1 for r in rows if r["last"] and (timezone.now() - r["last"]).days <= 7)},
        "query": request.GET.urlencode(),
    })


@staff_member_required
def panel_export(request):
    _course, _q, _level, _order, rows = _filtered_rows(request)
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="avance_alumnos_{timezone.localdate():%Y%m%d}.csv"'
    resp.write("﻿")  # para que Excel reconozca los acentos
    w = csv.writer(resp, delimiter=";")
    levels = [lv["code"] for lv in course_map.load_map()["levels"]]
    w.writerow(["Nombre", "RUT", "Correo", "Curso", "Código curso", "Capítulos aprobados", "Capítulos disponibles",
                "Avance %", "Puntaje ejercicios %", "Nivel completado", "Nivel en curso"]
               + [f"{c} aprobados" for c in levels]
               + ["Prueba de nivel", "Nivel MCER (prueba)", "Puntaje total", "Listening", "Reading", "Fecha prueba",
                  "Último certificado", "Fecha certificado", "Certificado anulado", "Última actividad"])
    for r in rows:
        ov, t, c = r["ov"], r["test"], r["cert"]
        w.writerow([r["name"], r["rut"], r["user"].email, r["course"].name if r["course"] else "",
                    r["course"].code if r["course"] else "", ov["done"], ov["count"], ov["pct"],
                    ov["avg"] if ov["avg"] is not None else "", ov["reached"] or "",
                    ov["current"]["code"] if ov["current"] else ""]
                   + [f"{lv['done']}/{lv['count']}" for lv in ov["levels"]]
                   + [t.get_test_display() if t else "", t.level if t else "", t.total if t else "",
                      t.listening if t else "", t.reading if t else "",
                      timezone.localtime(t.created_at).strftime("%d-%m-%Y") if t else "",
                      c.code if c else "", timezone.localtime(c.issued_at).strftime("%d-%m-%Y") if c else "",
                      ("sí" if c.revoked else "no") if c else "",
                      timezone.localtime(r["last"]).strftime("%d-%m-%Y %H:%M") if r["last"] else ""])
    return resp


@staff_member_required
def panel_student(request, user_id):
    user = get_object_or_404(get_user_model().objects.select_related("profile", "profile__course"), pk=user_id)
    row = services.rows([user])[0]
    return render(request, "school/student.html", {
        "row": row, "student": user, "ov": row["ov"],
        "tests": LevelResult.objects.filter(user=user)[:20],
        "certificates": Certificate.objects.filter(user=user),
        "courses": Course.objects.all(),
    })


@staff_member_required
@require_POST
def panel_student_course(request, user_id):
    user = get_object_or_404(get_user_model(), pk=user_id)
    profile = get_profile(user)
    cid = request.POST.get("course", "")
    profile.course = Course.objects.filter(pk=int(cid)).first() if cid.isdigit() else None
    profile.save(update_fields=["course", "updated_at"])
    messages.success(request, "Curso del alumno actualizado.")
    return redirect("panel_student", user_id=user.pk)


@staff_member_required
@require_POST
def certificate_revoke(request, code):
    cert = get_object_or_404(Certificate, code=code)
    if request.POST.get("accion") == "restaurar":
        cert.revoked, cert.revoked_reason, cert.revoked_at, cert.revoked_by = False, "", None, None
        messages.success(request, f"Certificado {cert.code} restaurado: vuelve a figurar como vigente.")
    else:
        cert.revoked = True
        cert.revoked_reason = request.POST.get("motivo", "").strip()[:255] or "Anulado por el administrador"
        cert.revoked_at = timezone.now()
        cert.revoked_by = request.user
        messages.success(request, f"Certificado {cert.code} anulado.")
    cert.save()
    return redirect(request.POST.get("next") or reverse("panel_student", args=[cert.user_id]))


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["name", "code", "description", "active"]


@staff_member_required
def panel_courses(request):
    form = CourseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        course = form.save(commit=False)
        course.teacher = request.user
        course.save()
        messages.success(request, f"Curso «{course.name}» creado. Código para tus alumnos: {course.code}")
        return redirect("panel_courses")
    courses = []
    for c in Course.objects.select_related("teacher"):
        courses.append({"c": c, "n": c.students.count(),
                        "url": request.build_absolute_uri(reverse("signup")) + f"?curso={c.code}"})
    return render(request, "school/courses.html", {"form": form, "courses": courses})


@staff_member_required
@require_POST
def course_toggle(request, pk):
    course = get_object_or_404(Course, pk=pk)
    course.active = not course.active
    course.save(update_fields=["active"])
    messages.success(request, f"«{course.name}»: {'acepta' if course.active else 'ya no acepta'} inscripciones.")
    return redirect("panel_courses")


@staff_member_required
def panel_videos(request):
    """Revisa en el navegador del profesor cuáles videos de canciones permiten verse dentro de la app."""
    from curriculum import course_map, songs
    from curriculum.services import current_packages
    packages = current_packages()
    rows = []
    for code in course_map.load_map()["order"]:
        for s in songs.for_chapter(code):
            if s["kind"] == "clasico":
                rows.append({"code": code, "n": course_map.number(code), "title": s["title"], "artist": s["artist"],
                             "id": s["youtube"], "watch": s["watch_url"],
                             "chapter": packages[code].title if code in packages else code})
    return render(request, "school/videos.html", {"rows": rows})
