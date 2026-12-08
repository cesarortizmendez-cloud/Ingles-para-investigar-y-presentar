"""Retroalimentación educativa del repaso: qué se esperaba, por qué, el ejemplo completo y la frase para decir en voz alta.

Cada función devuelve un dict que usa templates/review/_feedback.html:
  correct, title, yours, expected, diff (letras marcadas), sentence_html (oración con la respuesta resaltada),
  sentence_es, meaning, notes [(etiqueta, texto)], say (frase en inglés para escuchar y decir), copy (forma que el
  alumno debe escribir una vez si falló).
"""
from __future__ import annotations

import difflib
import re

from django.utils.html import escape
from django.utils.safestring import mark_safe

from learning_core.normalize import normalize


def char_diff(yours: str, expected: str) -> dict:
    """Marca letra a letra lo que sobra en tu respuesta y lo que falta, para ver el error exacto."""
    a, b = (yours or "").strip(), (expected or "").strip()
    sm = difflib.SequenceMatcher(None, a.lower(), b.lower())
    mine, right = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            mine.append(escape(a[i1:i2])); right.append(escape(b[j1:j2]))
        else:
            if i2 > i1:
                mine.append(f'<del>{escape(a[i1:i2])}</del>')
            if j2 > j1:
                right.append(f'<ins>{escape(b[j1:j2])}</ins>')
    return {"yours": mark_safe("".join(mine)), "expected": mark_safe("".join(right)), "ratio": sm.ratio()}


def highlight(sentence: str, phrase: str) -> str:
    if not sentence:
        return ""
    if phrase:
        m = re.search(re.escape(phrase), sentence, re.IGNORECASE)
        if m:
            return mark_safe(escape(sentence[:m.start()]) + "<mark>" + escape(m.group(0)) + "</mark>" + escape(sentence[m.end():]))
    return mark_safe(escape(sentence))


def closeness_note(yours: str, expected: str, ratio: float) -> str | None:
    y, e = normalize(yours), normalize(expected)
    if not y:
        return None
    if y.replace(" ", "") == e.replace(" ", ""):
        return "Casi: solo cambian los espacios entre palabras."
    if ratio >= 0.8:
        return "Estuviste muy cerca: compara letra por letra (en rojo lo que sobra, en verde lo que falta)."
    if e.startswith(y) or y in e:
        return "Te faltó parte de la expresión: en inglés se usa completa."
    return None


def lexis(entry: dict, answer: str, correct: bool) -> dict:
    form = entry["form"]
    d = char_diff(answer, form)
    notes = []
    near = None if correct else closeness_note(answer, form, d["ratio"])
    if near:
        notes.append(("Tu respuesta", near))
    if entry.get("confusions"):
        notes.append(("Ojo con", entry["confusions"]))
    if entry.get("collocations"):
        notes.append(("Se combina con", " · ".join(entry["collocations"])))
    if entry.get("family"):
        notes.append(("Familia de palabras", " · ".join(entry["family"])))
    if entry.get("register"):
        notes.append(("Registro", entry["register"]))
    return {
        "correct": correct,
        "title": "¡Correcto!" if correct else "Aún no: así se dice",
        "yours": d["yours"] if (answer and not correct) else "", "expected": d["expected"] if not correct else escape(form),
        "meaning": entry.get("meaning_es", ""),
        "sentence_html": highlight(entry.get("example", ""), form),
        "sentence_es": entry.get("example_es", ""),
        "notes": notes,
        "say": entry.get("example") or form,
        "copy": "" if correct else form,
    }


def _strip_markers(text: str) -> str:
    return re.sub(r"\(\d+\)\s*", "", text).strip()


def activity(act: dict, response: dict, correct: bool, feedback: list[str]) -> dict:
    """Retroalimentación para una actividad cerrada del capítulo que vuelve en el repaso."""
    t = act["type"]
    out = {"correct": correct, "title": "¡Correcto!" if correct else "Revisemos la respuesta",
           "yours": "", "expected": "", "meaning": "", "sentence_html": "", "sentence_es": "",
           "notes": [], "say": "", "copy": ""}
    seen = set()

    def note(label, text):
        if text and text not in seen:
            seen.add(text); out["notes"].append((label, text))

    if t == "choice":
        right = next((o for o in act.get("options", []) if o["id"] == act.get("answer")), None)
        mine = next((o for o in act.get("options", []) if o["id"] == response.get("option")), None)
        if right:
            out["expected"] = escape(right["text"])
            out["say"] = right["text"] if re.search(r"[A-Za-z]{3}", right["text"]) else ""
        if mine and not correct:
            out["yours"] = escape(mine["text"])
        note("Por qué", act.get("explanation"))
    elif t == "short_text":
        exp = (act.get("accept") or [""])[0]
        d = char_diff(response.get("text", ""), exp)
        out["expected"] = d["expected"] if not correct else escape(exp)
        if not correct:
            out["yours"] = d["yours"]
            note("Tu respuesta", closeness_note(response.get("text", ""), exp, d["ratio"]))
        if len(act.get("accept") or []) > 1:
            note("También se acepta", " · ".join(act["accept"][1:4]))
        note("Recuerda", act.get("hint"))
        note("Por qué", act.get("explanation"))
        out["say"] = exp
        out["copy"] = "" if correct else exp
    elif t == "dictation":
        exp = act.get("answer", "")
        d = char_diff(response.get("text", ""), exp)
        out["expected"] = d["expected"] if not correct else escape(exp)
        if not correct:
            out["yours"] = d["yours"]
        out["say"] = exp
    elif t == "cloze":
        gaps = act.get("gaps", {})
        def fill(m):
            k = m.group(1)
            return "⁣" + (gaps.get(k, {}).get("accept") or ["…"])[0] + "⁤"
        filled = re.sub(r"\[\[(\w+)\]\]", fill, act.get("text", ""))
        html = escape(_strip_markers(filled)).replace("⁣", "<mark>").replace("⁤", "</mark>")
        out["sentence_html"] = mark_safe(html)
        out["say"] = _strip_markers(filled.replace("⁣", "").replace("⁤", ""))
        mine = response.get("gaps", {})
        wrong = [k for k in gaps if normalize(mine.get(k, "")) not in {normalize(x) for x in gaps[k].get("accept", [])}]
        for k in wrong:
            exp = (gaps[k].get("accept") or [""])[0]
            note(f"Espacio {k}", f"escribiste «{mine.get(k, '') or '—'}»; va «{exp}». {gaps[k].get('hint', '')}".strip())
    elif t == "listening":
        if act.get("transcript"):
            out["sentence_html"] = escape(act["transcript"])
        out["sentence_es"] = act.get("translation_es", "")
    for f in feedback or []:
        if t in ("short_text", "dictation") and (f.startswith("Forma esperada") or f.startswith("Se esperaba")):
            continue
        if t == "cloze" and f.startswith("Espacio"):
            continue
        note("Corrección", f)
    return out
