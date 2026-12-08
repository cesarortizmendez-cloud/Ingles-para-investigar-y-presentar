"""Pruebas de nivel (ubicación y cierre de cada nivel) con puntaje estimado tipo TOEIC Listening & Reading."""
from __future__ import annotations

import json
import random
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.urls import reverse

from learning_core import levels as L

from .models import LevelResult

KIND_ORDER = {"pregunta-respuesta": 0, "conversación": 1, "charla": 2, "oración": 3, "texto": 4, "lectura": 5}


@lru_cache(maxsize=1)
def load_bank() -> dict:
    path = Path(settings.CONTENT_DIR) / "levels" / "banco.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["by_id"] = {it["id"]: it for it in data["items"]}
    return data


def get_test(slug: str) -> dict | None:
    t = load_bank()["tests"].get(slug)
    return {**t, "slug": slug} if t else None


def seen_ids(user) -> set[str]:
    ids = set()
    for answers in LevelResult.objects.filter(user=user).values_list("answers", flat=True):
        ids.update(a.get("id") for a in answers or [])
    return ids


def build_test(user, slug: str, seed: int | None = None) -> list[dict]:
    """Elige las preguntas: por sección y nivel, primero las que el alumno no ha visto; orden de fácil a difícil."""
    test = get_test(slug)
    bank = load_bank()["items"]
    seen = seen_ids(user)
    rng = random.Random(seed)
    chosen = []
    for section in ("listening", "reading"):
        for level in test["levels"]:
            pool = [it for it in bank if it["section"] == section and it["level"] == level]
            rng.shuffle(pool)
            pool.sort(key=lambda it: it["id"] in seen)          # no vistas primero (orden estable)
            chosen += pool[: test["per_level"]]
    lvl_idx = {lv: i for i, lv in enumerate(L.ITEM_LEVELS)}
    chosen.sort(key=lambda it: (it["section"] != "listening", lvl_idx[it["level"]], KIND_ORDER[it["kind"]]))
    return chosen


def grade(user, slug: str, item_ids: list[str], post) -> LevelResult:
    bank = load_bank()
    test = get_test(slug)
    answers, scored = [], []
    for iid in item_ids:
        it = bank["by_id"].get(iid)
        if not it:
            continue
        raw = post.get(f"q-{iid}", "")
        chosen = int(raw) if raw.isdigit() else None
        ok = chosen == it["answer"]
        answers.append({"id": iid, "chosen": chosen, "correct": ok})
        scored.append({"section": it["section"], "level": it["level"], "correct": ok})
    result = L.score_test(scored, max_level=test["levels"][-1])
    lvl = result["level"]
    return LevelResult.objects.create(
        user=user, test=slug, bank_version=bank["version"], listening=result["listening"]["score"],
        reading=result["reading"]["score"], total=lvl["total"], level=lvl["code"],
        detail={"listening": result["listening"], "reading": result["reading"], "level": lvl}, answers=answers)


def plan_url(slug: str) -> str | None:
    """Enlace a la sección del nivel en el menú de capítulos (A1, A2, B1, B2, C1)."""
    if slug in L.BY_CODE:
        return reverse("catalog") + f"#nivel-{slug}"
    return None


def recommendation(level_code: str) -> dict:
    rec = L.recommend(level_code)
    plan = {**rec["plan"], "url": plan_url(rec["plan"]["slug"])}
    fallback = {**rec["fallback"], "url": plan_url(rec["fallback"]["slug"])} if rec.get("fallback") else None
    return {"plan": plan, "fallback": fallback}


def scale_rows(current: str | None = None) -> list[dict]:
    """Filas de la tabla de niveles con la sección del curso que lleva al nivel siguiente."""
    by_from = {}
    for step in L.PATH:
        by_from.setdefault(step["from"], step)
    rows = []
    for lv in L.LEVELS:
        step = by_from.get(lv["code"]) or (L.PATH[0] if lv["code"] == "PRE" else None)
        rows.append({**lv, "total_txt": f"{lv['total'][0]} – {lv['total'][1]}",
                     "min_l_txt": "menos de 60" if lv["code"] == "PRE" else str(lv["min_l"]),
                     "min_r_txt": "menos de 60" if lv["code"] == "PRE" else str(lv["min_r"]),
                     "current": lv["code"] == current,
                     "plan": {**step, "url": plan_url(step["slug"])} if step else None})
    return rows


def latest(user) -> LevelResult | None:
    return LevelResult.objects.filter(user=user).first()


def summary(user) -> dict | None:
    """Último nivel estimado del alumno (para Inicio, Ruta y calendarios)."""
    r = latest(user)
    if not r:
        return None
    lvl = L.BY_CODE[r.level]
    return {"result": r, "code": r.level, "label": lvl["label"], "desc": lvl["desc"], "total": r.total,
            "listening": r.listening, "reading": r.reading, "next": (r.detail.get("level") or {}).get("next"),
            "url": reverse("level_result", args=[r.pk]), "recommendation": recommendation(r.level)}
