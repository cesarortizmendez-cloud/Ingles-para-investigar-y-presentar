"""Escala de niveles MCER y puntaje estimado tipo TOEIC Listening & Reading (sin Django).

Tabla del curso (mínimos por sección según la correspondencia publicada entre TOEIC L&R y el MCER):

    Nivel        Descripción              Total (10–990)   Mín. Listening   Mín. Reading
    Inferior A1  Sin dominio funcional    10 – 115         < 60             < 60
    A1           Principiante             120 – 220        60               60
    A2           Elemental                225 – 545        110              115
    B1           Intermedio               550 – 780        275              275
    B2           Intermedio alto          785 – 940        400              385
    C1           Avanzado                 945 – 990        490              455

Cómo se estima el puntaje (es una ESTIMACIÓN de práctica, no un puntaje oficial):
  1. Cada pregunta del banco tiene un nivel (A1…C1) y, por lo tanto, una dificultad.
  2. Con las respuestas de una sección se estima la habilidad del alumno (modelo de Rasch,
     máxima verosimilitud con un previo suave para que no se dispare con todo bien o todo mal).
  3. La habilidad se convierte a la escala 5–495 con anclas: quien acierta ~60 % de las preguntas
     de un nivel queda justo en el mínimo de ese nivel en la tabla.
  4. El nivel global es el más bajo entre el del total, el de Listening y el de Reading.
"""
from __future__ import annotations

import math

LEVELS = (
    {"code": "PRE", "label": "Inferior a A1", "desc": "Sin dominio funcional", "total": (10, 115), "min_l": 5, "min_r": 5},
    {"code": "A1", "label": "A1", "desc": "Principiante", "total": (120, 220), "min_l": 60, "min_r": 60},
    {"code": "A2", "label": "A2", "desc": "Elemental", "total": (225, 545), "min_l": 110, "min_r": 115},
    {"code": "B1", "label": "B1", "desc": "Intermedio", "total": (550, 780), "min_l": 275, "min_r": 275},
    {"code": "B2", "label": "B2", "desc": "Intermedio alto", "total": (785, 940), "min_l": 400, "min_r": 385},
    {"code": "C1", "label": "C1", "desc": "Avanzado", "total": (945, 990), "min_l": 490, "min_r": 455},
)
ORDER = [lv["code"] for lv in LEVELS]
BY_CODE = {lv["code"]: lv for lv in LEVELS}
ITEM_LEVELS = ("A1", "A2", "B1", "B2", "C1")

# Dificultad (escala logit) de las preguntas de cada nivel.
DIFFICULTY = {"A1": -2.0, "A2": -1.0, "B1": 0.0, "B2": 1.0, "C1": 2.0}
# Acertar ~60 % de las preguntas de un nivel ⇒ habilidad = dificultad + 0,41 ⇒ mínimo de ese nivel.
AT_THRESHOLD = math.log(0.60 / 0.40)


def _anchors(min_key: str) -> list[tuple[float, float]]:
    pts = [(-3.6, 5.0)]
    for code in ITEM_LEVELS:
        pts.append((DIFFICULTY[code] + AT_THRESHOLD, float(BY_CODE[code][min_key])))
    pts.append((3.6, 495.0))
    return pts


ANCHORS = {"listening": _anchors("min_l"), "reading": _anchors("min_r")}


def _interp(x: float, pts: list[tuple[float, float]]) -> float:
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def estimate_theta(responses: list[tuple[str, bool]], prior_sd: float = 2.0) -> float:
    """Habilidad (logit) a partir de [(nivel_de_la_pregunta, correcta), …]. MAP con previo N(0, prior_sd)."""
    if not responses:
        return -3.6
    theta = 0.0
    for _ in range(50):
        grad, hess = -theta / prior_sd ** 2, -1.0 / prior_sd ** 2
        for level, correct in responses:
            p = 1.0 / (1.0 + math.exp(-(theta - DIFFICULTY[level])))
            grad += (1.0 if correct else 0.0) - p
            hess -= p * (1 - p)
        step = grad / hess
        theta -= step
        theta = max(-4.0, min(4.0, theta))
        if abs(step) < 1e-6:
            break
    return theta


def round5(x: float) -> int:
    return int(5 * round(x / 5))


def section_score(responses: list[tuple[str, bool]], section: str) -> int:
    """Puntaje estimado 5–495 de una sección ("listening" o "reading")."""
    return max(5, min(495, round5(_interp(estimate_theta(responses), ANCHORS[section]))))


def level_from_total(total: int) -> str:
    code = "PRE"
    for lv in LEVELS:
        if total >= lv["total"][0]:
            code = lv["code"]
    return code


def level_from_section(score: int, section: str) -> str:
    key = "min_l" if section == "listening" else "min_r"
    code = "PRE"
    for lv in LEVELS[1:]:
        if score >= lv[key]:
            code = lv["code"]
    return code


def overall_level(listening: int, reading: int) -> dict:
    """Nivel global = el más bajo entre total, Listening y Reading (como la tabla exige ambos mínimos)."""
    total = listening + reading
    by_total = level_from_total(total)
    by_l = level_from_section(listening, "listening")
    by_r = level_from_section(reading, "reading")
    code = min((by_total, by_l, by_r), key=ORDER.index)
    nxt = ORDER[ORDER.index(code) + 1] if code != "C1" else None
    gap = None
    if nxt:
        lv = BY_CODE[nxt]
        gap = {"level": nxt, "listening": max(0, lv["min_l"] - listening), "reading": max(0, lv["min_r"] - reading),
               "total": max(0, lv["total"][0] - total)}
    return {"code": code, "label": BY_CODE[code]["label"], "desc": BY_CODE[code]["desc"], "total": total,
            "listening": listening, "reading": reading, "by_total": by_total, "by_listening": by_l,
            "by_reading": by_r, "next": gap}


def score_test(answers: list[dict], max_level: str | None = None) -> dict:
    """answers = [{"section": "listening"|"reading", "level": "A2", "correct": bool}, …] → resultado completo.

    max_level: nivel más alto que la prueba mide. Una prueba sin preguntas de B2 no puede dar puntaje
    de B2: el puntaje queda bajo el mínimo del nivel siguiente."""
    out = {}
    caps = {"listening": 495, "reading": 495}
    if max_level and max_level != "C1":
        above = BY_CODE[ORDER[ORDER.index(max_level) + 1]]
        caps = {"listening": above["min_l"] - 5, "reading": above["min_r"] - 5}
    for section in ("listening", "reading"):
        resp = [(a["level"], bool(a["correct"])) for a in answers if a["section"] == section]
        per_level = {}
        for lvl, ok in resp:
            d = per_level.setdefault(lvl, [0, 0])
            d[0] += int(ok)
            d[1] += 1
        out[section] = {"score": min(caps[section], section_score(resp, section)), "theta": round(estimate_theta(resp), 2),
                        "correct": sum(ok for _, ok in resp), "count": len(resp),
                        "per_level": {k: {"correct": v[0], "count": v[1]} for k, v in sorted(per_level.items(), key=lambda kv: ORDER.index(kv[0]))}}
    lvl = overall_level(out["listening"]["score"], out["reading"]["score"])
    return {"listening": out["listening"], "reading": out["reading"], "level": lvl}


# ------------------------------------------------------------ niveles del curso
# Secciones del curso «Inglés gratis»: cada una lleva al nivel de su código (A1 → C1).
PATH = (
    {"slug": "A1", "from": "PRE", "to": "A1", "name": "Nivel A1 · Principiante", "available": True},
    {"slug": "A2", "from": "A1", "to": "A2", "name": "Nivel A2 · Elemental", "available": True},
    {"slug": "B1", "from": "A2", "to": "B1", "name": "Nivel B1 · Intermedio", "available": True},
    {"slug": "B2", "from": "B1", "to": "B2", "name": "Nivel B2 · Intermedio alto", "available": True},
    {"slug": "C1", "from": "B2", "to": "C1", "name": "Nivel C1 · Avanzado", "available": False},
)


def recommend(level_code: str) -> dict:
    """Nivel del curso recomendado para empezar según el nivel estimado (el avance es libre; esto solo sugiere)."""
    idx = ORDER.index(level_code)
    for step in PATH:
        if ORDER.index(step["to"]) > idx:
            alt = None
            if not step["available"]:
                avail = [s for s in PATH if s["available"]]
                alt = avail[-1]
            return {"plan": step, "fallback": alt}
    return {"plan": PATH[-1], "fallback": [s for s in PATH if s["available"]][-1]}
