"""Genera learning_core/data/en_words.txt.gz (ortografía) y en_freq.txt (palabras del curso por frecuencia).

Uso:  python tools/escritura/build_dict.py [ruta/en_US.dic]

- en_words: expande el diccionario Hunspell en_US (SCOWL, licencia permisiva: ver
  learning_core/data/LICENSE-SCOWL.txt) aplicando sus prefijos y sufijos.
- en_freq: todas las palabras inglesas de los textos del curso (content/), ordenadas por frecuencia;
  sirve para ordenar las sugerencias («¿quisiste decir…?»).
"""
from __future__ import annotations

import collections
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "learning_core" / "data"


def load_affixes(aff: Path):
    rules = {}
    lines = aff.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        p = lines[i].split()
        if len(p) == 4 and p[0] in ("PFX", "SFX") and p[2] in ("Y", "N"):
            kind, flag, cross, n = p[0], p[1], p[2] == "Y", int(p[3])
            entries = []
            for line in lines[i + 1:i + 1 + n]:
                q = line.split()
                strip = "" if q[2] == "0" else q[2]
                add = "" if q[3] == "0" else q[3].split("/")[0]
                cond = q[4] if len(q) > 4 else "."
                rx = re.compile(("^" + cond) if kind == "PFX" else (cond + "$"))
                entries.append((strip, add, rx))
            rules[flag] = (kind, cross, entries)
            i += n
        i += 1
    return rules


def expand(word: str, flags: str, rules) -> set[str]:
    out = {word}
    sfx_forms = []
    for f in flags:
        if f in rules and rules[f][0] == "SFX":
            for strip, add, rx in rules[f][2]:
                if rx.search(word) and (not strip or word.endswith(strip)):
                    w = (word[: len(word) - len(strip)] if strip else word) + add
                    out.add(w)
                    if rules[f][1]:
                        sfx_forms.append(w)
    for f in flags:
        if f in rules and rules[f][0] == "PFX":
            for strip, add, rx in rules[f][2]:
                for base in [word] + (sfx_forms if rules[f][1] else []):
                    if rx.search(base) and (not strip or base.startswith(strip)):
                        out.add(add + base[len(strip):])
    return out


def main():
    dic = Path(sys.argv[1] if len(sys.argv) > 1 else "/usr/share/hunspell/en_US.dic")
    rules = load_affixes(dic.with_suffix(".aff"))
    words: set[str] = set()
    for line in dic.read_text(encoding="utf-8").splitlines()[1:]:
        if not line.strip():
            continue
        w, _, flags = line.partition("/")
        words |= expand(w, flags, rules)
    words = {w for w in words if re.fullmatch(r"[A-Za-z][A-Za-z'\-.]*", w)}
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "en_words.txt.gz", "wt", encoding="utf-8", compresslevel=9) as fh:
        fh.write("\n".join(sorted(words)))
    # frecuencias del inglés que aparece en el curso
    freq = collections.Counter()

    def walk(x, key=""):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, k)
        elif isinstance(x, list):
            for v in x:
                walk(v, key)
        elif isinstance(x, str) and key in ("text", "body", "example", "form", "en", "answer", "transcript", "accept",
                                             "good", "bad", "line", "lyrics"):
            for t in re.findall(r"[A-Za-z]+(?:'[a-z]+)?", x):
                freq[t.lower()] += 1
    for f in list((ROOT / "content").rglob("*.json")):
        walk(json.loads(f.read_text(encoding="utf-8")))
    lower = {w.lower() for w in words}
    common = [w for w, _ in freq.most_common() if w in lower]
    (OUT / "en_freq.txt").write_text("\n".join(common), encoding="utf-8")
    print(f"{len(words)} formas · {len(common)} palabras frecuentes del curso")


if __name__ == "__main__":
    main()
