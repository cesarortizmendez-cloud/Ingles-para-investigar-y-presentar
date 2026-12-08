"""Agrega las guías de gramática desplegables (tools/gramatica/guias/*.txt) al contenido.

Uso:  python tools/gramatica/build.py

- Capítulos B y D: agrega «guide» a la cápsula de gramática (recurso XNN-RG) y sube la versión.
- Capítulos C01 y C11: crea la cápsula XNN-RG y la muestra en la lección «descubrir».
Es idempotente: si la guía ya está igual, no cambia nada.
Los generadores (tools/plan40 y tools/base20) también leen estas guías, así que una
regeneración futura conserva el mismo contenido.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

import guia  # noqa: E402
from learning_core import contract  # noqa: E402

DAY_VERSION = "1.3.0"
CHANGE = {"version": DAY_VERSION, "date": "2026-12-08",
          "change": "Gramática: guía completa y desplegable por partes (forma, usos, errores típicos y autoevaluación)."}
C_CAPSULES = {
    "C01": ("C01.2", "Presentarse profesionalmente: tiempos y preposiciones"),
    "C11": ("C11.2", "Explicar resultados: cifras, comparaciones y cautela"),
}


def patch(v: str) -> str:
    major, minor, p = (int(x) for x in v.split("."))
    return f"{major}.{minor}.{p + 1}"


def bump(v: str) -> str:
    major, minor, _ = (int(x) for x in v.split("."))
    return f"{major}.{minor + 1}.0"


def main() -> None:
    guides = guia.load_all()
    changed, errors = [], []
    for path in sorted((ROOT / "content" / "days").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        before = json.dumps(data, sort_keys=True)
        for r in data["resources"]:
            if r.get("type") == "capsule":
                g = guides.get(data["id"])
                if g is None:
                    errors.append(f"{data['id']}: falta la guía de gramática")
                    continue
                r["guide"] = g
        q = data.get("quality") or {}
        if isinstance(q.get("changelog"), list) and not any(c.get("version") == DAY_VERSION for c in q["changelog"]):
            q["changelog"].append(CHANGE)
        if json.dumps(data, sort_keys=True) != before:
            old = json.loads(before)["version"]
            data["version"] = DAY_VERSION if old < DAY_VERSION else patch(old)
            changed.append(path)
        errors += contract.validate(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for code, (lesson_id, title) in C_CAPSULES.items():
        path = ROOT / "content" / "chapters" / f"{code}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        before = json.dumps(data, sort_keys=True)
        rid = f"{code}-RG"
        res = {"id": rid, "type": "capsule", "title": title, "guide": guides[code],
               "fictional_data": False,
               "provenance": {"author": "Equipo editorial del curso (Claude, revisión pendiente)",
                              "license": "Original del proyecto", "year": 2026, "adaptation": "texto didáctico original"}}
        data["resources"] = [r for r in data["resources"] if r["id"] != rid] + [res]
        for lesson in data["lessons"]:
            if lesson["id"] == lesson_id and rid not in lesson["resources"]:
                lesson["resources"] = [rid] + lesson["resources"]
        if json.dumps(data, sort_keys=True) != before:
            old = json.loads(before)
            data["version"] = bump(old["version"]) if old["version"] == data["version"] else data["version"]
            changed.append(path)
        errors += contract.validate(data)
        indent = 2 if path.read_text(encoding="utf-8").startswith("{\n  ") else 1
        path.write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")
    print(f"{len(guides)} guías · {len(changed)} archivos actualizados")
    if errors:
        print("\n".join(errors))
        sys.exit(1)


if __name__ == "__main__":
    main()
