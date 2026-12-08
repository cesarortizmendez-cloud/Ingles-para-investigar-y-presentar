"""Guías de gramática desplegables (una por capítulo).

Las guías se escriben en tools/gramatica/guias/*.txt con un formato de líneas muy simple,
pensado para que un profesor pueda corregirlas sin tocar código:

    @@ B01                      inicio de la guía del capítulo B01
    idea: …                     la idea central en una o dos frases (siempre visible)
    ## Título de la parte       cada parte se muestra como una pestaña desplegable
    p: párrafo                  admite **negrita**
    h: col 1 | col 2 | col 3    encabezado de una tabla
    t: celda | celda | celda    fila de la tabla
    e: English = Español        ejemplo con botón de audio
    u: Caso = English = Español caso de uso (situación real + ejemplo)
    x: incorrecto => correcto = por qué      error típico
    q: pregunta => respuesta    autoevaluación (la respuesta se muestra al tocar)
    n: nota                     recuadro destacado

Uso:  load_all() -> {"B01": guía, …}   ·   load(code) -> guía o None
"""
from __future__ import annotations

import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUIAS = HERE / "guias"
_BOLD = re.compile(r"\*\*(.+?)\*\*")


def rich(text: str) -> str:
    """Texto seguro para HTML con **negrita**."""
    return _BOLD.sub(r"<strong>\1</strong>", html.escape(text.strip(), quote=False))


def _split(s: str, sep: str, n: int) -> list[str]:
    parts = [p.strip() for p in s.split(sep, n - 1)]
    if len(parts) != n:
        raise ValueError(f"se esperaban {n} partes separadas por «{sep}»: {s!r}")
    return parts


def parse(text: str, source: str = "") -> dict[str, dict]:
    guides: dict[str, dict] = {}
    g = sec = None

    def block(kind):
        if sec is None:
            raise ValueError(f"{source}: «{kind}» fuera de una parte (falta ##) en {g and g['code']}")
        if sec["blocks"] and sec["blocks"][-1]["type"] == kind and kind != "p":
            return sec["blocks"][-1]
        b = {"type": kind, "items": []}
        sec["blocks"].append(b)
        return b

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#!"):
            continue
        try:
            if line.startswith("@@"):
                code = line[2:].strip()
                g = guides[code] = {"code": code, "idea": "", "sections": []}
                sec = None
            elif line.startswith("## "):
                sec = {"title": line[3:].strip(), "blocks": []}
                g["sections"].append(sec)
            elif line.startswith("idea:"):
                g["idea"] = rich(line[5:])
            else:
                tag, _, body = line.partition(":")
                body = body.strip()
                if tag == "p":
                    b = block("p")
                    b["html"] = rich(body)
                elif tag == "n":
                    block("note")["items"].append(rich(body))
                elif tag == "h":
                    b = {"type": "table", "head": [rich(c) for c in body.split("|")], "rows": []}
                    sec["blocks"].append(b)
                elif tag == "t":
                    b = sec["blocks"][-1] if sec["blocks"] and sec["blocks"][-1]["type"] == "table" else None
                    if b is None:
                        b = {"type": "table", "head": [], "rows": []}
                        sec["blocks"].append(b)
                    b["rows"].append([rich(c) for c in body.split("|")])
                elif tag == "e":
                    en, es = _split(body, " = ", 2)
                    block("ex")["items"].append({"en": en, "es": rich(es)})
                elif tag == "u":
                    case, en, es = _split(body, " = ", 3)
                    block("use")["items"].append({"case": rich(case), "en": en, "es": rich(es)})
                elif tag == "x":
                    bad, rest = _split(body, " => ", 2)
                    good, why = _split(rest, " = ", 2)
                    block("err")["items"].append({"bad": bad, "good": good, "why": rich(why)})
                elif tag == "q":
                    qq, a = _split(body, " => ", 2)
                    block("quiz")["items"].append({"q": rich(qq), "a": rich(a)})
                else:
                    raise ValueError(f"etiqueta desconocida «{tag}»")
        except Exception as exc:  # mensaje claro con archivo y línea
            raise ValueError(f"{source}:{n}: {exc}") from exc
    for code, gd in guides.items():
        if not gd["idea"] or len(gd["sections"]) < 3:
            raise ValueError(f"{source}: la guía {code} necesita «idea:» y al menos 3 partes")
    return guides


def load_all() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for f in sorted(GUIAS.glob("*.txt")):
        for code, gd in parse(f.read_text(encoding="utf-8"), f.name).items():
            if code in out:
                raise ValueError(f"guía {code} repetida ({f.name})")
            out[code] = gd
    return out


_CACHE: dict[str, dict] | None = None


def load(code: str) -> dict | None:
    global _CACHE
    if _CACHE is None:
        _CACHE = load_all()
    return _CACHE.get(code)
