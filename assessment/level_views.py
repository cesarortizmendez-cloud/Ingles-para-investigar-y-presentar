"""Páginas de nivel: escala MCER/TOEIC, pruebas de ubicación y de cada nivel, y resultados."""
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from learning_core import levels as L

from . import levels_service as S
from .models import DiagnosticResult, LevelResult


@login_required
def level_index(request):
    summary = S.summary(request.user)
    tests = []
    for slug in ("ubicacion", "salida-base20", "salida-plan40", "nivel-b2"):
        t = S.get_test(slug)
        last = LevelResult.objects.filter(user=request.user, test=slug).first()
        tests.append({**t, "last": last, "levels_txt": " · ".join(t["levels"]),
                      "count": 2 * t["per_level"] * len(t["levels"])})
    return render(request, "assessment/levels.html", {
        "summary": summary, "rows": S.scale_rows(summary["code"] if summary else None), "tests": tests,
        "history": LevelResult.objects.filter(user=request.user)[:10],
        "diagnostic": DiagnosticResult.objects.filter(user=request.user).first(),
        "note": S.load_bank()["note"],
    })


@login_required
def level_test(request, slug):
    test = S.get_test(slug)
    if not test:
        raise Http404("Prueba desconocida.")
    if request.method == "POST":
        ids = [i for i in request.POST.get("items", "").split(",") if i]
        if not ids:
            return redirect("level_test", slug=slug)
        result = S.grade(request.user, slug, ids, request.POST)
        return redirect("level_result", pk=result.pk)
    items = S.build_test(request.user, slug)
    listening = [it for it in items if it["section"] == "listening"]
    reading = [it for it in items if it["section"] == "reading"]
    return render(request, "assessment/level_test.html", {
        "test": test, "listening": listening, "reading": reading, "ids": ",".join(it["id"] for it in items),
        "count": len(items), "note": S.load_bank()["note"],
    })


@login_required
def level_result(request, pk):
    result = get_object_or_404(LevelResult, pk=pk, user=request.user)
    bank = S.load_bank()
    test = S.get_test(result.test)
    review = []
    for a in result.answers:
        it = bank["by_id"].get(a["id"])
        if it:
            review.append({"item": it, "chosen": a["chosen"], "correct": a["correct"],
                           "letters": "ABCD"[: len(it["options"])]})
    lvl = result.detail.get("level", {})
    target = test.get("target")
    reached = target and L.ORDER.index(result.level) >= L.ORDER.index(target)
    return render(request, "assessment/level_result.html", {
        "r": result, "test": test, "lvl": lvl, "level": L.BY_CODE[result.level], "review": review,
        "detail": result.detail, "rows": S.scale_rows(result.level), "rec": S.recommendation(result.level),
        "target": target, "reached": reached, "note": bank["note"],
        "pct_l": round(result.listening * 100 / 495), "pct_r": round(result.reading * 100 / 495),
    })
