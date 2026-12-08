from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.urls import reverse

from activities.models import Attempt
from accounts.models import get_profile
from activities.viewmodels import build

from learning_core.presenters import pick_variant

from . import course_map, songs
from .services import (chapter_status, current_package, current_packages, lesson, mark_opened,
                       recovery_activities, resources_by_id)


@login_required
def catalog(request):
    """Menú del curso: niveles A1 → C1 y sus capítulos con nombre, con el avance del alumno."""
    from assessment import levels_service
    ov = course_map.overview(request.user)
    level = levels_service.summary(request.user)
    return render(request, "curriculum/catalog.html", {
        "ov": ov, "cmap": course_map.load_map(), "level": level,
        "rows": levels_service.scale_rows(level["code"] if level else None),
    })


def _phrase(data: dict) -> tuple[str, str]:
    lex = data.get("language_focus", {}).get("lexis", [])
    if lex and lex[0].get("example"):
        return lex[0]["example"], lex[0].get("example_es", "")
    return "", ""


@login_required
def chapter_detail(request, code: str):
    """Página de un capítulo: sus bloques (vocabulario, gramática, escucha…), el avance y el puntaje."""
    packages = current_packages()
    pkg = packages.get(code)
    n = course_map.number(code)
    if pkg is None or pkg.kind not in ("chapter", "day") or n is None:
        raise Http404("Capítulo no disponible todavía.")
    attempts = list(Attempt.objects.filter(user=request.user, chapter_code=code)
                    .exclude(source__in=["diagnostico", "diferido"]).order_by("created_at")
                    .values("activity_id", "status", "score", "activity_type"))
    prog = course_map.chapter_progress(pkg, attempts, course_map._pron_for(course_map.pron_context([request.user.pk])[request.user.pk], code))
    blocks = prog["blocks"]
    next_block = next((b for b in blocks if b["done"] < b["total"]), blocks[0])
    order = course_map.load_map()["order"]
    idx = order.index(code)
    prev_code = next((c for c in reversed(order[:idx]) if c in packages), None)
    next_code = next((c for c in order[idx + 1:] if c in packages), None)
    level_code = course_map.level_of(code)
    level = next(lv for lv in course_map.load_map()["levels"] if lv["code"] == level_code)
    phrase_en, phrase_es = _phrase(pkg.data)
    state = chapter_status(request.user, pkg) if pkg.kind == "chapter" else None
    return render(request, "curriculum/chapter.html", {
        "pkg": pkg, "data": pkg.data, "n": n, "blocks": blocks, "progress": prog, "next_block": next_block,
        "level": level, "level_pos": level["chapters"].index(code) + 1, "level_count": len(level["chapters"]),
        "level_chapters": [{"code": c, "n": num, "here": c == code, "available": c in packages,
                            "title": packages[c].title if c in packages else c}
                           for c, num in zip(level["chapters"], level["numbers"])],
        "prev": {"code": prev_code, "n": course_map.number(prev_code), "title": packages[prev_code].title} if prev_code else None,
        "next": {"code": next_code, "n": course_map.number(next_code), "title": packages[next_code].title} if next_code else None,
        "phrase_en": phrase_en, "phrase_es": phrase_es,
        "total_minutes": sum(b["minutes"] for b in blocks),
        "state": state,
        "recovery": recovery_activities(pkg.data, request.user) if state and state["recovery_needed"] else [],
        "rule": course_map.load_map()["rule"],
        "songs": songs.for_chapter(code),
    })


@login_required
def lesson_view(request, code: str, lesson_id: str):
    pkg = current_package(code)
    if pkg is None:
        raise Http404("Contenido no disponible.")
    lsn = lesson(pkg.data, lesson_id)
    if lsn is None:
        raise Http404("Lección inexistente.")
    if pkg.kind in ("chapter", "day"):
        mark_opened(request.user, code)
    profile = get_profile(request.user)
    resources = resources_by_id(pkg.data)
    show_all = request.GET.get("variantes") == "todas"
    acts = lsn["activities"] if show_all else pick_variant(lsn["activities"], profile.specialty)
    here = reverse("lesson", args=[code, lesson_id])
    source = "diagnostico" if pkg.kind == "diagnostic" else "leccion"
    vms = [build(activity=a, package=pkg, user=request.user, lesson_id=lesson_id, resources=resources,
                 profile=profile, next_url=here, source=source) for a in acts]
    lessons = pkg.data["lessons"]
    idx = next(i for i, x in enumerate(lessons) if x["id"] == lesson_id)
    has_variants = any(a.get("variant_group") for a in lsn["activities"])
    pron_state = None
    if pkg.kind in ("chapter", "day") and course_map.vocab_words(pkg):
        from .models import PronunciationScore
        pron_state = {"chapter": code, "threshold": profile.pron_threshold, "on": not profile.no_mic_mode,
                      "url": reverse("pron_record"),
                      "best": dict(PronunciationScore.objects.filter(user=request.user, chapter_code=code)
                                   .values_list("text", "best"))}
    return render(request, "curriculum/lesson.html", {
        "pron_state": pron_state,
        "pkg": pkg, "data": pkg.data, "lesson": lsn, "activities": vms,
        "lesson_resources": [resources[r] for r in lsn.get("resources", []) if r in resources],
        "prev": lessons[idx - 1] if idx > 0 else None,
        "next": lessons[idx + 1] if idx + 1 < len(lessons) else None,
        "has_variants": has_variants, "show_all": show_all, "is_diagnostic": pkg.kind == "diagnostic",
        "is_day": pkg.kind == "day", "chapter_n": course_map.number(code), "level_code": course_map.level_of(code),
        "voice": profile.tts_voice,
    })


@login_required
def deferred_view(request, code: str):
    pkg = current_package(code)
    if pkg is None or pkg.kind != "chapter":
        raise Http404("Capítulo no disponible.")
    state = chapter_status(request.user, pkg)
    if not state["deferred_available"]:
        if state["deferred_window"]:
            messages.info(request, f"La confirmación diferida se abre el {state['deferred_window'][0]:%d-%m-%Y}.")
        else:
            messages.info(request, "Primero aprueba provisionalmente el capítulo.")
        return redirect("chapter", code=code)
    profile = get_profile(request.user)
    resources = resources_by_id(pkg.data)
    here = reverse("deferred", args=[code])
    deferred = pkg.data["assessment"]["deferred_check"]
    vms = [build(activity=a, package=pkg, user=request.user, lesson_id="deferred", resources=resources,
                 profile=profile, next_url=here, source="diferido") for a in deferred["activities"]]
    return render(request, "curriculum/deferred.html", {
        "pkg": pkg, "data": pkg.data, "activities": vms, "state": state,
        "deferred_resources": [resources[r] for r in deferred.get("resources", []) if r in resources],
    })


@login_required
def diagnostic_index(request):
    pkg = current_package("DX01")
    if pkg is None:
        raise Http404("El diagnóstico no está importado (python manage.py import_content).")
    rows = []
    for lsn in pkg.data["lessons"]:
        ids = [a["id"] for a in lsn["activities"]]
        done = Attempt.objects.filter(user=request.user, source="diagnostico", activity_id__in=ids) \
            .values("activity_id").distinct().count()
        rows.append({"lesson": lsn, "done": done, "total": len(ids)})
    return render(request, "curriculum/diagnostic_index.html", {"pkg": pkg, "rows": rows})


@login_required
@require_POST
def pron_record(request):
    """Guarda la mejor nota de pronunciación de una palabra del vocabulario (la manda static/js/pronounce.js)."""
    from django.http import JsonResponse
    from accounts.models import get_profile
    from .models import PronunciationScore
    code = request.POST.get("chapter", "")
    text = request.POST.get("text", "").strip()
    try:
        score = max(0, min(100, int(float(request.POST.get("score", "0")))))
    except ValueError:
        return JsonResponse({"ok": False}, status=400)
    pkg = current_packages().get(code)
    if not pkg or text not in {w for ws in course_map.vocab_words(pkg).values() for w in ws}:
        return JsonResponse({"ok": False, "message": "Esta palabra no es del vocabulario del capítulo."}, status=400)
    obj, _ = PronunciationScore.objects.get_or_create(user=request.user, chapter_code=code, text=text)
    obj.attempts += 1
    if score > obj.best:
        obj.best = score
    obj.save()
    profile = get_profile(request.user)
    thr = profile.pron_threshold
    return JsonResponse({"ok": True, "best": obj.best, "threshold": thr, "passed": obj.best >= thr,
                         "required": not profile.no_mic_mode})


@login_required
@require_POST
def pron_threshold(request):
    """Cambia la nota mínima de pronunciación del alumno (⚙️ Ajustes)."""
    from django.http import JsonResponse
    from accounts.models import get_profile
    try:
        value = int(request.POST.get("value", ""))
    except ValueError:
        return JsonResponse({"ok": False}, status=400)
    value = max(50, min(100, round(value / 5) * 5))
    profile = get_profile(request.user)
    profile.pron_threshold = value
    profile.save(update_fields=["pron_threshold", "updated_at"])
    return JsonResponse({"ok": True, "threshold": value})
