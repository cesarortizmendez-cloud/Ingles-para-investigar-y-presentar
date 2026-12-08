"""Genera content/canciones.json: dos canciones por capítulo (A1–B2).

Uso:  python tools/canciones/build.py
Valida: cada capítulo de niveles.json tiene exactamente 2 canciones; cada video usa un ID de verified_ids.txt
(verificado en búsquedas de YouTube); las tradicionales traen letra completa + traducción y sus «blanks» existen.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from data_clasicos import CLASSIC  # noqa: E402
from data_tradicionales import TRAD  # noqa: E402

# capítulo → [canción 1, canción 2]. Clásicos: (título, artista). Tradicionales: "trad:clave".
PLAN = {
    "B01": [("Hello, Goodbye", "The Beatles"), "trad:are_you_sleeping"],
    "B02": [("ABC", "The Jackson 5"), "trad:alphabet_song"],
    "B03": [("Englishman in New York", "Sting"), "trad:my_bonnie"],
    "B04": [("We Are Family", "Sister Sledge"), "trad:clementine"],
    "B05": [("Hello", "Lionel Richie"), "trad:twinkle"],
    "B06": [("Friday I'm in Love", "The Cure"), "trad:mulberry_bush"],
    "B07": [("She Works Hard for the Money", "Donna Summer"), "trad:farmer_in_the_dell"],
    "B08": [("Banana Pancakes", "Jack Johnson"), "trad:polly_kettle"],
    "B09": [("Here Comes the Sun", "The Beatles"), "trad:ball_game"],
    "B10": [("Eight Days a Week", "The Beatles"), "trad:row_your_boat"],
    "B11": [("Downtown", "Petula Clark"), "trad:london_bridge"],
    "B12": [("Money, Money, Money", "ABBA"), "trad:hot_cross_buns"],
    "B13": [("Leaving on a Jet Plane", "Peter, Paul and Mary"), "trad:railroad"],
    "B14": [("Hotel California", "Eagles"), "trad:home_sweet_home"],
    "B15": [("Take Me Home, Country Roads", "John Denver"), "trad:oh_susanna"],
    "B16": [("Yesterday", "The Beatles"), ("Summer of '69", "Bryan Adams")],
    "B17": [("Yellow Submarine", "The Beatles"), ("I Saw Her Standing There", "The Beatles")],
    "B18": [("I'm Gonna Be (500 Miles)", "The Proclaimers"), ("I Will Survive", "Gloria Gaynor")],
    "B19": [("Blowin' in the Wind", "Bob Dylan"), ("Where Is the Love?", "The Black Eyed Peas")],
    "B20": [("What a Wonderful World", "Louis Armstrong"), ("Don't Worry, Be Happy", "Bobby McFerrin")],
    "D01": [("Hello", "Adele"), ("Let It Be", "The Beatles")],
    "D02": [("9 to 5", "Dolly Parton"), ("Every Breath You Take", "The Police")],
    "D03": [("Does Your Mother Know", "ABBA"), ("Do You Believe in Magic", "The Lovin' Spoonful")],
    "D04": [("Walking on Sunshine", "Katrina and the Waves"), ("(Sittin' On) The Dock of the Bay", "Otis Redding")],
    "D05": [("Seasons of Love", "Original Broadway Cast of Rent"), ("When I'm Sixty-Four", "The Beatles")],
    "D06": [("Stronger (What Doesn't Kill You)", "Kelly Clarkson"), ("The Best", "Tina Turner")],
    "D07": [("Count on Me", "Bruno Mars"), ("Lovely Day", "Bill Withers")],
    "C01": [("Unwritten", "Natasha Bedingfield"), ("Lean on Me", "Bill Withers")],
    "D08": [("I Just Called to Say I Love You", "Stevie Wonder"), ("Help!", "The Beatles")],
    "D09": [("Love Story", "Taylor Swift"), ("Yellow", "Coldplay")],
    "D10": [("Oops!... I Did It Again", "Britney Spears"), ("Did You Ever Have to Make Up Your Mind?", "The Lovin' Spoonful")],
    "D11": [("Somebody That I Used to Know", "Gotye feat. Kimbra"), ("While My Guitar Gently Weeps", "The Beatles")],
    "D12": [("I Still Haven't Found What I'm Looking For", "U2"), ("Have You Ever Seen the Rain", "Creedence Clearwater Revival")],
    "D13": [("Since U Been Gone", "Kelly Clarkson"), ("We've Only Just Begun", "Carpenters")],
    "D14": [("My Way", "Frank Sinatra"), ("The Long and Winding Road", "The Beatles")],
    "D15": [("Born This Way", "Lady Gaga"), ("Born to Run", "Bruce Springsteen")],
    "D16": [("Rome Wasn't Built in a Day", "Morcheeba"), ("I Was Made for Lovin' You", "KISS")],
    "D17": [("Torn", "Natalie Imbruglia"), ("Broken Wings", "Mr. Mister")],
    "D18": [("It Must Have Been Love", "Roxette"), ("Should I Stay or Should I Go", "The Clash")],
    "D19": [("Hallelujah", "Jeff Buckley"), ("I've Just Seen a Face", "The Beatles")],
    "D20": [("We Will Rock You", "Queen"), ("Under Pressure", "Queen & David Bowie")],
    "D21": [("Viva la Vida", "Coldplay"), ("Fix You", "Coldplay")],
    "D22": [("I Will Always Love You", "Whitney Houston"), ("Que Sera, Sera (Whatever Will Be, Will Be)", "Doris Day")],
    "D23": [("Could You Be Loved", "Bob Marley & The Wailers"), ("Maybe I'm Amazed", "Paul McCartney")],
    "D24": [("Losing My Religion", "R.E.M."), ("Bohemian Rhapsody", "Queen")],
    "D25": [("Ain't No Mountain High Enough", "Marvin Gaye & Tammi Terrell"), ("Higher Love", "Steve Winwood")],
    "D26": [("All You Need Is Love", "The Beatles"), ("Can't Buy Me Love", "The Beatles")],
    "D27": [("The Sound of Silence", "Simon & Garfunkel"), ("A Hard Day's Night", "The Beatles")],
    "D28": [("The Scientist", "Coldplay"), ("Hey Jude", "The Beatles")],
    "C11": [("She Blinded Me with Science", "Thomas Dolby"), ("Space Oddity", "David Bowie")],
    "D29": [("You're the One That I Want", "John Travolta & Olivia Newton-John"), ("The Man Who Sold the World", "David Bowie")],
    "D30": [("Ironic", "Alanis Morissette"), ("Bitter Sweet Symphony", "The Verve")],
    "D31": [("Because of You", "Kelly Clarkson"), ("Rolling in the Deep", "Adele")],
    "D32": [("If You Leave Me Now", "Chicago"), ("If You Love Somebody Set Them Free", "Sting")],
    "D33": [("If I Had $1000000", "Barenaked Ladies"), ("If I Were a Boy", "Beyoncé")],
    "D34": [("Penny Lane", "The Beatles"), ("Big Yellow Taxi", "Joni Mitchell")],
    "D35": [("Imagine", "John Lennon"), ("Man in the Mirror", "Michael Jackson")],
    "D36": [("Don't Stop Believin'", "Journey"), ("Let's Get It Started", "The Black Eyed Peas")],
    "D37": [("The Climb", "Miley Cyrus"), ("Up Where We Belong", "Joe Cocker & Jennifer Warnes")],
    "D38": [("Tell Me Why", "The Beatles"), ("Why Does It Always Rain on Me?", "Travis")],
    "D39": [("Somebody Told Me", "The Killers"), ("I Heard It Through the Grapevine", "Marvin Gaye")],
    "D40": [("We Are the Champions", "Queen"), ("Hall of Fame", "The Script feat. will.i.am")],
}

# Guía con clave distinta al título (dos canciones con el mismo título).
GUIDE_KEY = {("Hello", "Adele"): "Hello (Adele)"}

ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def load_verified() -> dict[tuple[str, str], str]:
    out = {}
    for raw in (HERE / "verified_ids.txt").read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.startswith("#"):
            continue
        title, artist, vid = raw.split("|")
        assert ID_RE.match(vid), raw
        out[(title, artist)] = vid
    return out


def load_captions() -> dict[str, str]:
    """{id: "M" | "A" | "N"} — subtítulos escritos por el sello, solo automáticos o ninguno (subtitulos.txt)."""
    out = {}
    for raw in (HERE / "subtitulos.txt").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.startswith("#"):
            vid, cat, *_ = raw.split("|")
            assert cat in ("M", "A", "N"), raw
            out[vid] = cat
    return out


def load_lyric_videos() -> dict[tuple[str, str], str]:
    out = {}
    for raw in (HERE / "videos_con_letra.txt").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.startswith("#"):
            title, artist, vid = raw.split("|")
            assert ID_RE.match(vid), raw
            out[(title, artist)] = vid
    return out


def cloze(lines: list[tuple[str, str]], blanks: list[str]) -> list[dict]:
    items, used = [], set()
    for word in blanks:
        rx = re.compile(r"\b" + re.escape(word) + r"\b")
        for i, (en, _es) in enumerate(lines):
            if i in used:
                continue
            m = rx.search(en)
            if m:
                items.append({"line": i, "before": en[:m.start()], "answer": word, "after": en[m.end():]})
                used.add(i)
                break
        else:
            raise SystemExit(f"blank «{word}» no aparece en una línea libre")
    return sorted(items, key=lambda x: x["line"])


def build() -> dict:
    verified = load_verified()
    captions = load_captions()
    lyric_videos = load_lyric_videos()
    levels = json.loads((ROOT / "content" / "niveles.json").read_text(encoding="utf-8"))["levels"]
    chapters = [c for lv in levels for c in lv["chapters"]]
    missing = [c for c in chapters if c not in PLAN]
    extra = [c for c in PLAN if c not in chapters]
    if missing or extra:
        raise SystemExit(f"capítulos sin canciones: {missing} · sobran: {extra}")
    seen_videos: dict[str, str] = {}
    out: dict = {"version": 1, "chapters": {}}
    for code in chapters:
        songs = []
        for item in PLAN[code]:
            if isinstance(item, str):
                key = item.split(":", 1)[1]
                t = TRAD[key]
                assert t["lines"] and all(en and es for en, es in t["lines"]), key
                songs.append({
                    "kind": "tradicional", "key": key, "title": t["title"], "artist": "Tradicional (dominio público)",
                    "about": t["about"], "grammar": t["grammar"],
                    "lines": [{"en": en, "es": es} for en, es in t["lines"]],
                    "cloze": cloze(t["lines"], t["blanks"]),
                    "search": t["search"],
                })
            else:
                title, artist = item
                vid = verified.get((title, artist))
                if not vid:
                    raise SystemExit(f"{code}: «{title}» de {artist} sin ID verificado")
                if vid in seen_videos:
                    raise SystemExit(f"{code}: video repetido {vid} (ya en {seen_videos[vid]})")
                seen_videos[vid] = code
                if vid not in captions:
                    raise SystemExit(f"{code}: «{title}» sin revisión de subtítulos en subtitulos.txt")
                lyric = lyric_videos.get((title, artist))
                about, words, grammar, task = CLASSIC[GUIDE_KEY.get(item, title)]
                pairs = [w.split("=", 1) for w in words.split(";")]
                songs.append({
                    "kind": "clasico", "title": title, "artist": artist, "youtube": vid,
                    "captions": captions[vid],
                    "lyric_video": lyric if lyric and lyric != vid else None,
                    "lyrics_in_video": lyric == vid,
                    "about": about, "grammar": grammar, "task": task,
                    "words": [{"en": en.strip(), "es": es.strip()} for en, es in pairs],
                })
        assert len(songs) == 2, code
        out["chapters"][code] = songs
    return out


if __name__ == "__main__":
    data = build()
    dest = ROOT / "content" / "canciones.json"
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    n = sum(len(v) for v in data["chapters"].values())
    trad = sum(1 for v in data["chapters"].values() for s in v if s["kind"] == "tradicional")
    print(f"OK {dest.relative_to(ROOT)}: {len(data['chapters'])} capítulos, {n} canciones ({n - trad} con video, {trad} tradicionales)")
