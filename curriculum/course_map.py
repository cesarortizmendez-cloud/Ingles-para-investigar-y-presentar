"""Vozly: niveles A1 → C1 con capítulos con nombre (content/niveles.json) y el avance de cada alumno.

Un capítulo es cualquier paquete de contenido (los antiguos días B01…B20 y D01…D40, y los capítulos C01, C11).
Regla única de aprobación (learning_core.plan.day_progress): al menos el 80 % de los ejercicios respondidos y
al menos el 70 % de aciertos en el primer intento de los ejercicios con puntaje automático (cerrados y escritura).
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.urls import reverse

from learning_core import contract, grading, plan
from learning_core import levels as L

BLOCK_LABELS = {
    "vocabulario": ("Vocabulario", "🔤"),
    "gramatica": ("Gramática", "🧩"),
    "escucha": ("Escucha", "🎧"),
    "lectura": ("Lectura", "📄"),
    "habla": ("Habla", "🎙️"),
    "escritura": ("Escritura", "✍️"),
    "comprender": ("Comprender", "📄"),
    "descubrir": ("Descubrir", "🔎"),
    "escuchar": ("Escuchar", "🎧"),
    "recuperar": ("Recuperar y aplicar", "🧩"),
    "producir": ("Producir", "🎙️"),
    "tarea": ("Tarea final", "🏁"),
}


@lru_cache(maxsize=1)
def load_map() -> dict:
    path = Path(settings.CONTENT_DIR) / "niveles.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    n = 0
    for lv in data["levels"]:
        info = L.BY_CODE[lv["code"]]
        lv["label"] = info["label"]
        lv["desc"] = info["desc"]
        lv["numbers"] = []
        for _code in lv["chapters"]:
            n += 1
            lv["numbers"].append(n)
    data["order"] = [c for lv in data["levels"] for c in lv["chapters"]]
    data["number"] = {c: i for i, c in enumerate(data["order"], start=1)}
    data["level_of"] = {c: lv["code"] for lv in data["levels"] for c in lv["chapters"]}
    return data


def number(code: str) -> int | None:
    return load_map()["number"].get(code)


def level_of(code: str) -> str | None:
    return load_map()["level_of"].get(code)


def chapter_url(code: str) -> str:
    return reverse("chapter", args=[code])


def chapter_titles(packages: dict | None = None) -> dict[str, str]:
    """{"B03": "Capítulo 3 · Países, nacionalidades e idiomas", …} (para repaso y portafolio)."""
    from .services import current_packages
    packages = packages if packages is not None else current_packages()
    return {c: f"Capítulo {n} · {packages[c].title}" for c, n in load_map()["number"].items() if c in packages}


# ------------------------------------------------------------------ avance

def _units(pkg) -> dict[str, str]:
    """{id de ejercicio: unidad}. Las variantes por especialidad cuentan como un solo ejercicio."""
    return {a["id"]: a.get("variant_group") or a["id"]
            for lid, a in contract.iter_activities(pkg.data) if lid != "deferred"}


def vocab_words(pkg) -> dict[str, list[str]]:
    """{id del recurso «wordlist»: [palabras]} del vocabulario del capítulo (las que se pronuncian para avanzar)."""
    return {r["id"]: [w["form"] for w in r.get("words", []) if w.get("form")]
            for r in pkg.data.get("resources", []) if r.get("type") == "wordlist"}


def pron_context(user_ids) -> dict[int, dict]:
    """{user_id: {"on": exige pronunciación, "threshold": nota mínima, "best": {capítulo: {palabra: mejor nota}}}}.

    Quien estudia en modo sin micrófono no tiene la exigencia (no podría cumplirla)."""
    from accounts.models import Profile
    from .models import PronunciationScore
    ids = list(user_ids)
    out = {uid: {"on": True, "threshold": 80, "best": {}} for uid in ids}
    for uid, thr, nomic in Profile.objects.filter(user_id__in=ids).values_list("user_id", "pron_threshold", "no_mic_mode"):
        out[uid]["threshold"] = thr or 80
        out[uid]["on"] = not nomic
    for uid, ch, text, best in PronunciationScore.objects.filter(user_id__in=ids).values_list("user_id", "chapter_code", "text", "best"):
        out[uid]["best"].setdefault(ch, {})[text] = best
    return out


def _pron_for(ctx: dict | None, code: str) -> dict | None:
    if not ctx or not ctx.get("on"):
        return None
    return {"threshold": ctx["threshold"], "best": ctx["best"].get(code, {})}


def chapter_progress(pkg, attempts: list[dict], pron: dict | None = None) -> dict:
    """Avance de un capítulo a partir de los intentos (ordenados por fecha) de ese capítulo.

    pron = {"threshold": n, "best": {palabra: mejor nota}}: cada palabra del vocabulario es una unidad más del
    avance y cuenta solo si su mejor nota de pronunciación llega al mínimo. Sin pron (modo sin micrófono) no se exige."""
    units = _units(pkg)
    seen, first_closed = set(), []
    for a in attempts:
        unit = units.get(a["activity_id"])
        if unit is None or unit in seen:
            continue
        seen.add(unit)
        if a["activity_type"] in grading.SCORED_TYPES and a["status"] == grading.GRADED and a["score"] is not None:
            first_closed.append(a["score"])
    vocab = vocab_words(pkg) if pron else {}
    n_words = sum(len(v) for v in vocab.values())
    passed = {r: [w for w in ws if (pron["best"].get(w) or 0) >= pron["threshold"]] for r, ws in vocab.items()}
    n_passed = sum(len(v) for v in passed.values())
    prog = plan.day_progress(len(set(units.values())) + n_words, len(seen) + n_passed, first_closed)
    prog["pron"] = {"total": n_words, "passed": n_passed, "threshold": pron["threshold"]} if pron else None
    blocks = []
    for lsn in pkg.data["lessons"]:
        lunits = {units[a["id"]] for a in lsn["activities"] if a["id"] in units}
        label, icon = BLOCK_LABELS.get(lsn["kind"], (lsn["kind"].capitalize(), "•"))
        w_total = sum(len(vocab[r]) for r in lsn.get("resources", []) if r in vocab)
        w_done = sum(len(passed[r]) for r in lsn.get("resources", []) if r in passed)
        blocks.append({"kind": lsn["kind"], "label": label, "icon": icon, "minutes": lsn.get("minutes", 0),
                       "done": len(lunits & seen) + w_done, "total": len(lunits) + w_total, "lesson_id": lsn["id"],
                       "lesson": lsn, "exercises": len(lunits),
                       "words": {"done": w_done, "total": w_total, "threshold": pron["threshold"]} if w_total else None})
    prog["blocks"] = blocks
    return prog


def _attempts_by_user_chapter(user_ids) -> dict[int, dict[str, list]]:
    from activities.models import Attempt
    rows = (Attempt.objects.filter(user_id__in=list(user_ids)).exclude(source__in=["diagnostico", "diferido"])
            .order_by("created_at").values("user_id", "chapter_code", "activity_id", "status", "score", "activity_type"))
    out: dict[int, dict[str, list]] = {}
    for r in rows:
        out.setdefault(r["user_id"], {}).setdefault(r["chapter_code"], []).append(r)
    return out


def progress_all(user, packages: dict | None = None) -> dict[str, dict]:
    """{código: avance} para todos los capítulos del curso con contenido importado (una sola consulta)."""
    from .services import current_packages
    packages = packages if packages is not None else current_packages()
    by_chapter = _attempts_by_user_chapter([user.pk]).get(user.pk, {})
    pctx = pron_context([user.pk]).get(user.pk)
    return {c: chapter_progress(packages[c], by_chapter.get(c, []), _pron_for(pctx, c))
            for c in load_map()["order"] if c in packages}


def overview_from_progress(progress: dict[str, dict], packages: dict, recommended: str | None = None) -> dict:
    """Niveles con sus capítulos, el avance de cada uno y el resumen general del alumno."""
    cmap = load_map()
    levels, done_total, avail_total, scores = [], 0, 0, []
    reached = None          # último nivel cuyos capítulos están todos aprobados (en orden)
    chain = True
    for lv in cmap["levels"]:
        chapters = []
        for code, n in zip(lv["chapters"], lv["numbers"]):
            pkg = packages.get(code)
            p = progress.get(code) or {}
            state = "aprobado" if p.get("done") else "en_curso" if p.get("started") else "pendiente"
            chapters.append({"code": code, "n": n, "level": lv["code"], "title": pkg.title if pkg else code, "available": pkg is not None,
                             "progress": p, "state": state, "score": p.get("score"),
                             "pct": round((p.get("ratio") or 0) * 100), "url": chapter_url(code) if pkg else None})
            if p.get("score") is not None and p.get("started"):
                scores.append(p["score"])
        avail = [c for c in chapters if c["available"]]
        done = sum(1 for c in avail if c["state"] == "aprobado")
        lv_scores = [c["score"] for c in avail if c["score"] is not None and c["state"] != "pendiente"]
        complete = bool(avail) and done == len(avail)
        if chain and complete:
            reached = lv["code"]
        else:
            chain = False
        done_total += done
        avail_total += len(avail)
        levels.append({**{k: v for k, v in lv.items() if k not in ("chapters", "numbers")},
                       "chapters": chapters, "done": done, "count": len(avail), "complete": complete,
                       "pct": round(done * 100 / len(avail)) if avail else 0,
                       "avg": round(sum(lv_scores) * 100 / len(lv_scores)) if lv_scores else None,
                       "started": any(c["state"] != "pendiente" for c in avail),
                       "recommended": lv["code"] == recommended})
    # siguiente capítulo: el primero sin aprobar desde el nivel recomendado (o desde el principio)
    start_idx = next((i for i, lv in enumerate(levels) if lv["code"] == recommended), 0)
    if any(lv["started"] for lv in levels[:start_idx]):
        start_idx = 0
    candidates = [c for lv in levels[start_idx:] for c in lv["chapters"] if c["available"]]
    nxt = next((c for c in candidates if c["state"] != "aprobado"), None)
    current = next((lv for lv in levels if lv["count"] and not lv["complete"]), None)
    return {
        "levels": levels, "done": done_total, "count": avail_total,
        "pct": round(done_total * 100 / avail_total) if avail_total else 0,
        "avg": round(sum(scores) * 100 / len(scores)) if scores else None,
        "reached": reached, "reached_label": L.BY_CODE[reached]["label"] if reached else None,
        "current": current, "next": nxt, "started": any(lv["started"] for lv in levels),
    }


def overview(user, packages: dict | None = None) -> dict:
    from assessment.levels_service import latest
    from .services import current_packages
    packages = packages if packages is not None else current_packages()
    test = latest(user)
    recommended = None
    if test:
        rec = L.recommend(test.level)
        recommended = (rec["plan"] if rec["plan"]["available"] else rec["fallback"])["slug"]
    out = overview_from_progress(progress_all(user, packages), packages, recommended)
    out["test"] = test
    out["recommended"] = recommended
    return out
