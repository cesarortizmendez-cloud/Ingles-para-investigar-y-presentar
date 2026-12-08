"""Prepara cada actividad para la plantilla `activities/_activity.html`."""
import random

from learning_core import rubrics
from learning_core.presenters import cloze_segments
from tutor.providers import get_tutor

from .models import Attempt


def _shuffled(items: list[dict], seed: str, answer: list[str] | None = None) -> list[dict]:
    out = list(items)
    random.Random(seed).shuffle(out)
    if answer and [i["id"] for i in out] == list(answer) and len(out) > 1:
        out = out[1:] + out[:1]  # nunca mostrar la solución como orden inicial
    return out


# Ejercicios que se corrigen al instante sin recargar (static/js/cloze.js): verde si están completos.
INSTANT_TYPES = ("cloze", "short_text", "dictation", "choice", "numeric", "open_text")


def _cloze_view(activity: dict, attempts, latest) -> dict:
    """Espacios con su número (uno solo, dentro de la casilla), ancho según la respuesta y el estado del último
    intento: los correctos quedan fijos con ✓, los errores conservan lo escrito y llevan ✗. Intentos ilimitados."""
    import re
    gaps = activity["gaps"]
    given = (latest.response or {}).get("gaps", {}) if latest else {}
    status = ((latest.details or {}).get("gaps", {}) if latest else {})
    segs = []
    for s in cloze_segments(activity["text"]):
        if "gap" in s:
            k = s["gap"]
            longest = max([len(a) for a in gaps.get(k, {}).get("accept", [])] or [6])
            ok = status.get(k)
            segs.append({"gap": k, "width": max(4, longest + 1), "value": given.get(k, "") if latest else "",
                         "state": "ok" if ok is True else ("bad" if ok is False else "")})
        else:
            text = re.sub(r"\(\d+\)\s*", "", s["text"])     # el número va solo dentro de la casilla
            if text:
                segs.append({"text": text})
    first = attempts.order_by("created_at").first()
    return {"segments": segs, "cloze_done": bool(latest and latest.correct),
            "first_score": first.score if first else None}


def writing_view(attempt) -> dict | None:
    """Revisión de un texto escrito, lista para la plantilla activities/_writing_review.html."""
    from django.utils.safestring import mark_safe

    from learning_core import writing
    from learning_core.writing import rich_why

    rev = ((attempt.details or {}).get("writing") if attempt else None)
    if not rev:
        return None
    text = (attempt.response or {}).get("text", "")
    issues = [dict(i, n=n, why_html=mark_safe(rich_why(i["why"]))) for n, i in enumerate(rev["issues"], 1)]
    groups = {}
    for i in issues:
        groups.setdefault(i["kind"], []).append(i)
    order = ["gramática", "ortografía", "vocabulario", "puntuación", "mayúsculas", "estilo"]
    return {"rev": rev, "issues": issues, "marked": mark_safe(writing.marked_html(text, rev["issues"])),
            "groups": [(k, groups[k]) for k in order if k in groups],
            "errors": rev.get("errors", 0), "warnings": rev.get("warnings", 0),
            "met": sum(1 for q in rev["requirements"] if q["ok"]), "total": len(rev["requirements"])}


def build(*, activity: dict, package, user, lesson_id: str, resources: dict, profile, next_url: str,
          source: str = "leccion") -> dict:
    attempts = Attempt.objects.filter(user=user, activity_id=activity["id"]).order_by("-created_at")
    latest = attempts.first()
    vm = {
        "act": activity,
        "package": package,
        "lesson_id": lesson_id,
        "latest": latest,
        "n_attempts": attempts.count(),
        "next_url": next_url,
        "source": source,
        "voice": (activity.get("audio") or activity.get("model") or {}).get("voice") or profile.tts_voice,
        "act_resources": [resources[r] for r in activity.get("resources", []) if r in resources],
        "no_mic": profile.no_mic_mode,
    }
    kind = activity["type"]
    if kind in INSTANT_TYPES and not (kind == "open_text" and activity.get("rubric")):
        # Estado a la vista: completo (verde, con el puntaje del primer intento) o último error marcado en rojo.
        first = attempts.order_by("created_at").first()
        resp = (latest.response or {}) if latest else {}
        vm.update({"instant": True, "done": bool(latest and latest.correct),
                   "wrong": bool(latest and latest.status == "corregido" and not latest.correct),
                   "first_score": first.score if first else None,
                   "last_text": resp.get("text", "") if kind in ("short_text", "dictation", "open_text") else "",
                   "last_option": resp.get("option", "") if kind == "choice" else "",
                   "last_fields": resp.get("fields", {}) if kind == "numeric" else {}})
    if kind == "open_text":
        vm["writing"] = writing_view(latest)
        if not vm.get("instant") and latest:
            vm["last_text"] = (latest.response or {}).get("text", "")
    if kind == "cloze":
        vm.update(_cloze_view(activity, attempts, latest))
        vm["done"] = vm["cloze_done"]
    elif kind == "ordering":
        vm["items"] = _shuffled(activity["items"], activity["id"], activity["answer"])
        vm["positions"] = list(range(1, len(activity["items"]) + 1))
    elif kind == "listening":
        # AUD04: la transcripción solo se habilita después de responder.
        vm["show_transcript"] = latest is not None
    elif kind == "oral":
        from voice.models import Recording
        vm["recordings"] = list(Recording.objects.filter(user=user, activity_id=activity["id"])
                                .only("id", "created_at", "duration_s", "transcript", "mime").order_by("-created_at")[:3])
        vm["show_follow_ups"] = latest is not None
        tutor = get_tutor()
        vm["follow_ups"] = tutor.follow_up_questions(activity, (latest.response or {}).get("transcript", "") if latest else "")
        vm["tutor_name"] = tutor.name
    if activity.get("rubric"):
        vm["rubric_title"] = rubrics.RUBRICS[activity["rubric"]]["title"]
        if latest:
            vm["latest_rubric"] = latest.rubric_scores.order_by("-created_at").first()
    return vm
