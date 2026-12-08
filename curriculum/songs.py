"""Canciones del capítulo (content/canciones.json, generado por tools/canciones/build.py).

Dos por capítulo. Clásicas: video oficial de YouTube (ID verificado) + guía propia, sin letra.
Tradicionales (dominio público): letra completa con traducción y ejercicio de completar.
Son opcionales y no cuentan para el avance.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from django.conf import settings


@lru_cache(maxsize=1)
def load() -> dict:
    path = Path(settings.CONTENT_DIR) / "canciones.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    for songs in data.get("chapters", {}).values():
        for s in songs:
            if s["kind"] == "clasico":
                s["watch_url"] = f"https://www.youtube.com/watch?v={s['youtube']}"
                s["embed_url"] = (f"https://www.youtube-nocookie.com/embed/{s['youtube']}"
                                  "?autoplay=1&rel=0&cc_load_policy=1&cc_lang_pref=en&hl=es")
                # Letra y traducción con licencia (Musixmatch): la app no reproduce letras con derechos de autor.
                s["lyrics_url"] = "https://www.musixmatch.com/search?query=" + quote_plus(f"{s['title']} {s['artist']}")
                s["thumb_url"] = f"https://i.ytimg.com/vi/{s['youtube']}/hqdefault.jpg"
                s["has_captions"] = s.get("captions") in ("M", "A")
            else:
                s["watch_url"] = "https://www.youtube.com/results?search_query=" + quote_plus(s["search"])
                s["turns"] = [{"text": l["en"]} for l in s["lines"]]
                gaps = {c["line"]: c for c in s["cloze"]}
                s["cloze_rows"] = [gaps[i] for i in sorted(gaps)]
    return data.get("chapters", {})


def for_chapter(code: str) -> list[dict]:
    return load().get(code, [])
