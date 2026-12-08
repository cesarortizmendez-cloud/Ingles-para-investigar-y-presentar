"""Genera content/levels/banco.json desde tools/levels/bank.py y lo valida.

Uso:  python tools/levels/build.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import bank  # noqa: E402

VOICES = {"Mujer": "f", "Hombre": "m"}
LEVELS = ("A1", "A2", "B1", "B2", "C1")
L_KINDS = {"pregunta-respuesta", "conversación", "charla"}
R_KINDS = {"oración", "texto", "lectura"}
VERSION = "1.1.0"


def main():
    items, errors = [], []
    position_counter = {}
    for section, src, kinds in (("listening", bank.L, L_KINDS), ("reading", bank.R, R_KINDS)):
        for level in LEVELS:
            for i, (kind, content, question, options, answer, explain) in enumerate(src[level], start=1):
                iid = f"{'L' if section == 'listening' else 'R'}-{level}-{i}"
                if kind not in kinds:
                    errors.append(f"{iid}: tipo desconocido {kind}")
                n_opts = 3 if kind == "pregunta-respuesta" else 4
                if len(options) != n_opts or len(set(options)) != n_opts:
                    errors.append(f"{iid}: debe tener {n_opts} opciones distintas")
                if not 0 <= answer < len(options):
                    errors.append(f"{iid}: respuesta fuera de rango")
                # Equilibrar la posición de la respuesta correcta (A, B, C, D) rotando las opciones.
                counter = position_counter.setdefault(n_opts, 0)
                target = (counter * (2 if n_opts == 3 else 3) + 1) % n_opts
                position_counter[n_opts] = counter + 1
                shift = (target - answer) % n_opts
                options = options[-shift:] + options[:-shift] if shift else list(options)
                answer = target
                item = {"id": iid, "section": section, "level": level, "kind": kind, "options": options,
                        "answer": answer, "explain": explain}
                if section == "listening":
                    turns = [{"speaker": s, "gender": VOICES[s], "text": t} for s, t in content]
                    if kind == "pregunta-respuesta":
                        if question is not None or len(turns) != 1:
                            errors.append(f"{iid}: pregunta-respuesta lleva solo la frase inicial")
                        # Las opciones se oyen con la otra voz: «A. … B. … C. …»
                        other = "Hombre" if content[0][0] == "Mujer" else "Mujer"
                        for letter, opt in zip("ABC", options):
                            turns.append({"speaker": other, "gender": VOICES[other], "text": f"{letter}. {opt}"})
                    elif not question:
                        errors.append(f"{iid}: falta la pregunta escrita")
                    item["turns"] = turns
                    item["transcript"] = "\n".join(f"{t['speaker']}: {t['text']}" for t in turns)
                else:
                    if kind in ("oración", "texto") and content.count("____") != 1:
                        errors.append(f"{iid}: debe tener exactamente un espacio ____")
                    if kind == "lectura" and not question:
                        errors.append(f"{iid}: falta la pregunta")
                    item["text"] = content
                if question:
                    item["question"] = question
                items.append(item)
    for slug, t in bank.TESTS.items():
        for level in t["levels"]:
            for section, src in (("listening", bank.L), ("reading", bank.R)):
                if len(src[level]) < t["per_level"]:
                    errors.append(f"{slug}: faltan preguntas {section} {level}")
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    out = ROOT / "content" / "levels"
    out.mkdir(parents=True, exist_ok=True)
    data = {"version": VERSION, "tests": bank.TESTS, "items": items,
            "note": "Preguntas originales del curso en formato inspirado en TOEIC Listening & Reading. "
                    "El puntaje es una estimación de práctica; no es un puntaje oficial de ETS."}
    (out / "banco.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    by = {}
    for it in items:
        by.setdefault((it["section"], it["level"]), 0)
        by[(it["section"], it["level"])] += 1
    print(f"{len(items)} preguntas · " + ", ".join(f"{s[0].upper()}-{l}: {n}" for (s, l), n in sorted(by.items())))
    from collections import Counter
    print("posición de la respuesta correcta:", dict(sorted(Counter("ABCD"[it["answer"]] for it in items).items())))


if __name__ == "__main__":
    main()
