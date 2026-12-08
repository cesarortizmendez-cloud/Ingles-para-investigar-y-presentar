"""Revisión automática de textos escritos en inglés (ejercicios de escritura libre).

Sin IA y sin servicios externos: reglas explícitas pensadas para los errores típicos de
hispanohablantes, más un corrector ortográfico con el diccionario SCOWL/Hunspell en_US
(learning_core/data/en_words.txt.gz, licencia en LICENSE-SCOWL.txt).

review(text, activity) -> {
    "issues": [{"kind", "level", "start", "end", "text", "fix", "why"}],   # level: "error" | "aviso"
    "requirements": [{"label", "ok", "detail"}],
    "stats": {"words", "sentences"},
    "score": 0..1, "correct": bool,
}
Los «errores» son casos claros; los «avisos» son probables y no bajan el puntaje.
"""
from __future__ import annotations

import gzip
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from .normalize import contains_phrase

DATA = Path(__file__).resolve().parent / "data"
GRAM, ORTO, PUNT, MAYUS, VOCAB, ESTILO = "gramática", "ortografía", "puntuación", "mayúsculas", "vocabulario", "estilo"
ERROR, AVISO = "error", "aviso"


# ------------------------------------------------------------------ diccionario
@lru_cache(maxsize=1)
def _words() -> frozenset:
    with gzip.open(DATA / "en_words.txt.gz", "rt", encoding="utf-8") as fh:
        return frozenset(w for w in fh.read().split("\n") if w)


@lru_cache(maxsize=1)
def _lower_words() -> frozenset:
    return frozenset(w.lower() for w in _words())


@lru_cache(maxsize=1)
def _freq() -> dict:
    path = DATA / "en_freq.txt"
    words = path.read_text(encoding="utf-8").split("\n") if path.exists() else []
    return {w: i for i, w in enumerate(words)}


_BRIT = [(r"isation$", "ization"), (r"ise$", "ize"), (r"ised$", "ized"), (r"ises$", "izes"), (r"ising$", "izing"),
         (r"yse$", "yze"), (r"ysed$", "yzed"), (r"yses$", "yzes"), (r"ysing$", "yzing"), (r"our$", "or"),
         (r"ours$", "ors"), (r"tre$", "ter"), (r"tres$", "ters"), (r"ogue$", "og"), (r"ence$", "ense"),
         (r"lled$", "led"), (r"lling$", "ling"), (r"ller$", "ler"), (r"amme$", "am"), (r"ammes$", "ams")]
EXTRA_OK = {"ok", "okay", "email", "emails", "online", "website", "websites", "app", "apps", "covid", "wifi", "smartphone",
            "laptop", "laptops", "startup", "startups", "dataset", "datasets", "workflow", "feedback", "upload", "download",
            "e.g", "i.e", "etc", "vs", "mr", "mrs", "ms", "dr", "prof", "phd", "msc", "mba", "ai", "it's", "i'm", "i've",
            "i'd", "i'll", "kwh", "kg", "km", "cm", "mm", "co2", "pm", "am", "a.m", "p.m", "whatsapp", "linkedin", "zoom",
            "teams", "excel", "python", "matlab", "youtube", "google", "gmail", "selfie", "hashtag", "podcast", "blog"}


def known(word: str) -> bool:
    w = word.replace("’", "'")
    low = w.lower()
    if low in EXTRA_OK or w in _words() or low in _lower_words():
        return True
    if low.endswith("'s") and known(w[:-2]):
        return True
    for rx, rep in _BRIT:
        if re.search(rx, low) and re.sub(rx, rep, low) in _lower_words():
            return True
    if "-" in w:
        return all(known(p) for p in w.split("-") if p)
    return False


_ALPHA = "abcdefghijklmnopqrstuvwxyz'"


def _edits1(w: str) -> set[str]:
    splits = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    return ({a + b[1:] for a, b in splits if b} | {a + b[1] + b[0] + b[2:] for a, b in splits if len(b) > 1}
            | {a + c + b[1:] for a, b in splits if b for c in _ALPHA} | {a + c + b for a, b in splits for c in _ALPHA})


def suggest(word: str, n: int = 3) -> list[str]:
    low = word.lower()
    lw, fr = _lower_words(), _freq()
    e1 = {e for e in _edits1(low) if e in lw}
    cands = e1
    if not cands or not any(c in fr for c in cands):
        e2 = {e2 for e in _edits1(low) for e2 in _edits1(e) if e2 in fr} if len(low) <= 12 else set()
        cands = e1 | e2
    def dbl(c):
        return re.sub(r"(.)\1", r"\1", c) == re.sub(r"(.)\1", r"\1", low)
    ranked = sorted(cands, key=lambda c: (not dbl(c), c not in fr, fr.get(c, 10 ** 6), c[:1] != low[:1], abs(len(c) - len(low)), c))
    out = []
    for c in ranked[:n]:
        out.append(c.capitalize() if word[:1].isupper() else c)
    return out


# ------------------------------------------------------------------ listas
VERBS = """work live like love hate want need have go do make take get give say tell know think see look watch come play
study teach learn speak talk write read listen use help start finish open close call ask answer travel visit eat drink
cook buy sell pay walk run drive fly sleep wake leave arrive stay meet try plan prefer enjoy feel seem mean show find
build design develop test measure check analyze collect produce reduce increase decrease improve change move send
receive keep put begin become bring carry wear win lose spend understand remember forget believe hope wish agree depend
include provide require allow expect explain describe compare discuss present report suggest indicate focus manage lead
supervise support create prepare apply follow reach happen rain snow sing dance swim smoke practice belong contain
consist involve affect cause solve operate install repair maintain control monitor process store share update review
publish cost own earn save grow fall rise drop stop stand sit lie choose decide teach clean wash dress shop phone email
text post print copy draw paint fix connect calculate estimate deliver order book cancel rent miss pass fail""".split()
VERBS = list(dict.fromkeys(VERBS))
IRREG = {"go": ("went", "gone"), "have": ("had", "had"), "do": ("did", "done"), "make": ("made", "made"),
         "take": ("took", "taken"), "get": ("got", "got"), "give": ("gave", "given"), "say": ("said", "said"),
         "tell": ("told", "told"), "know": ("knew", "known"), "think": ("thought", "thought"), "see": ("saw", "seen"),
         "come": ("came", "come"), "teach": ("taught", "taught"), "speak": ("spoke", "spoken"),
         "write": ("wrote", "written"), "read": ("read", "read"), "eat": ("ate", "eaten"), "drink": ("drank", "drunk"),
         "buy": ("bought", "bought"), "sell": ("sold", "sold"), "pay": ("paid", "paid"), "run": ("ran", "run"),
         "drive": ("drove", "driven"), "fly": ("flew", "flown"), "sleep": ("slept", "slept"), "wake": ("woke", "woken"),
         "leave": ("left", "left"), "meet": ("met", "met"), "feel": ("felt", "felt"), "mean": ("meant", "meant"),
         "find": ("found", "found"), "build": ("built", "built"), "send": ("sent", "sent"), "keep": ("kept", "kept"),
         "put": ("put", "put"), "begin": ("began", "begun"), "become": ("became", "become"),
         "bring": ("brought", "brought"), "wear": ("wore", "worn"), "win": ("won", "won"), "lose": ("lost", "lost"),
         "spend": ("spent", "spent"), "understand": ("understood", "understood"), "forget": ("forgot", "forgotten"),
         "lead": ("led", "led"), "grow": ("grew", "grown"), "fall": ("fell", "fallen"), "rise": ("rose", "risen"),
         "stand": ("stood", "stood"), "sit": ("sat", "sat"), "lie": ("lay", "lain"), "choose": ("chose", "chosen"),
         "draw": ("drew", "drawn"), "show": ("showed", "shown"), "cost": ("cost", "cost"), "swim": ("swam", "swum"),
         "sing": ("sang", "sung")}
# Pasados mal formados típicos («teached») → forma correcta
BAD_PAST = {"teached": "taught", "buyed": "bought", "goed": "went", "thinked": "thought", "writed": "wrote",
            "maked": "made", "taked": "took", "finded": "found", "comed": "came", "eated": "ate", "drinked": "drank",
            "speaked": "spoke", "knowed": "knew", "builded": "built", "sended": "sent", "spended": "spent",
            "choosed": "chose", "leaved": "left", "payed": "paid", "studyed": "studied", "stoped": "stopped",
            "begined": "began", "runned": "ran", "putted": "put", "cutted": "cut", "readed": "read", "gived": "gave",
            "getted": "got", "haved": "had", "doed": "did", "feeled": "felt", "meeted": "met", "sleeped": "slept",
            "drived": "drove", "flyed": "flew", "brang": "brought", "bringed": "brought", "teached": "taught",
            "catched": "caught", "losed": "lost", "winned": "won", "telled": "told", "sayed": "said", "seed": "saw",
            "falled": "fell", "rised": "rose", "keeped": "kept", "standed": "stood", "sitted": "sat", "growed": "grew",
            "understanded": "understood", "forgetted": "forgot", "becomed": "became", "costed": "cost"}
# verbos de significado claro (para reglas como «want go»); se evitan los que también son sustantivos comunes
CLEAR = set("go come be see visit learn buy eat drink travel know speak talk live meet find make take get give say tell "
            "write read become improve start finish stay leave sleep swim arrive understand explain".split())
SHORT_ADJ = set("big small fast cheap easy hard long short old new young high low nice large late early happy busy hot "
                "cold warm safe slow strong weak clean quick rich poor tall heavy light near far smart wide deep".split())
IRREG_CMP = {"good": "better", "bad": "worse", "far": "further"}
DAYS = "monday tuesday wednesday thursday friday saturday sunday".split()
MONTHS = "january february april june july august september october november december".split()   # sin may ni march
PROPER = set(DAYS + MONTHS + """english spanish french german portuguese italian chinese japanese chilean american british
peruvian argentinian argentine mexican european brazilian canadian colombian bolivian uruguayan paraguayan venezuelan
ecuadorian cuban korean indian australian african asian latin""".split())
NUMWORDS = "two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty many several few".split()
SPANISH = set("""de que el los las y en por para con es soy mi muy pero también tambien gracias hola yo tu su una uno
del al como más mas esta este estoy tengo trabajo vivo nombre llamo porque cuando donde dónde ingeniero ingeniera
profesor profesora universidad empresa estudiante años hijo hija esposa esposo bien buenos días dias tardes noches""".split())
ES_EN = {"mi": "my", "y": "and", "de": "of / from", "con": "with", "es": "is", "soy": "I am", "pero": "but", "muy": "very",
         "para": "for / to", "gracias": "thank you", "hola": "hello", "también": "also / too", "tambien": "also / too",
         "porque": "because", "en": "in / at / on", "el": "the", "la": "the", "los": "the", "las": "the", "una": "a / an",
         "uno": "one", "tu": "your", "su": "his / her / their", "yo": "I", "como": "like / how", "cuando": "when",
         "donde": "where", "dónde": "where", "trabajo": "work / job", "nombre": "name", "años": "years", "bien": "fine / well",
         "estoy": "I am", "tengo": "I have", "vivo": "I live", "que": "that / what", "del": "of the", "al": "to the",
         "más": "more", "mas": "more", "esta": "this", "este": "this", "universidad": "university", "empresa": "company",
         "ingeniero": "engineer", "ingeniera": "engineer", "profesor": "teacher", "profesora": "teacher",
         "estudiante": "student", "hijo": "son", "hija": "daughter", "esposa": "wife", "esposo": "husband",
         "buenos": "good", "días": "morning / days", "dias": "days", "tardes": "afternoon", "noches": "evening / night",
         "llamo": "my name is", "por": "for / by"}
UNCOUNT = {"informations": "information", "advices": "advice", "equipments": "equipment", "furnitures": "furniture",
           "evidences": "evidence", "knowledges": "knowledge", "feedbacks": "feedback", "softwares": "software",
           "homeworks": "homework", "luggages": "luggage", "baggages": "baggage", "machineries": "machinery",
           "trainings": "training"}
ADJ_PLURAL = {"importants": "important", "differents": "different", "interestings": "interesting",
              "beautifuls": "beautiful", "expensives": "expensive", "excellents": "excellent", "usefuls": "useful",
              "necessarys": "necessary", "possibles": "possible", "difficults": "difficult", "easys": "easy",
              "bigs": "big", "smalls": "small", "greens": None, "reds": None}
CONTRACT = {"dont": "don't", "doesnt": "doesn't", "didnt": "didn't", "cant": "can't", "wont": "won't", "isnt": "isn't",
            "arent": "aren't", "wasnt": "wasn't", "werent": "weren't", "im": "I'm", "ive": "I've", "youre": "you're",
            "theyre": "they're", "shes": "she's", "thats": "that's", "whats": "what's", "wouldnt": "wouldn't",
            "shouldnt": "shouldn't", "couldnt": "couldn't", "havent": "haven't", "hasnt": "hasn't"}
AUX_SKIP = set("""does did do can could will would should must may might let make makes made help helps to doesn't didn't
don't can't won't cannot shouldn't couldn't wouldn't mustn't watch watched see saw hear heard""".split())
SUBJ_PREV = set("and but so because when if that while although usually always often never sometimes also then "
                "now today yes no well ok".split())
MODALS = "can could will would should must may might".split()
NEG_AUX = "doesn't didn't don't can't cannot couldn't won't wouldn't shouldn't mustn't".split()
PAST_HINT = r"yesterday|ago|last (?:week|month|year|night|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|in (?:19|20)\d\d"


def third(v: str) -> str:
    if v == "have":
        return "has"
    if v in ("go", "do"):
        return v + "es"
    if re.search(r"(s|sh|ch|x|z)$", v):
        return v + "es"
    if re.search(r"[^aeiou]y$", v):
        return v[:-1] + "ies"
    return v + "s"


def past(v: str) -> str:
    if v in IRREG:
        return IRREG[v][0]
    if v.endswith("e"):
        return v + "d"
    if re.search(r"[^aeiou]y$", v):
        return v[:-1] + "ied"
    return v + "ed"


def ing(v: str) -> str:
    if v.endswith("ie"):
        return v[:-2] + "ying"
    if v.endswith("e") and v not in ("be", "see", "agree"):
        return v[:-1] + "ing"
    if re.fullmatch(r"[^aeiou]*[aeiou][bdgmnprt]", v) and v not in ("open", "visit", "listen", "happen"):
        return v + v[-1] + "ing"
    return v + "ing"


THIRD = {third(v): v for v in VERBS}
PASTS = {}
for _v in VERBS:
    PASTS[past(_v)] = _v
    if _v in IRREG:
        PASTS[IRREG[_v][1]] = _v
PASTS.pop("read", None)
PASTS.pop("put", None)
PASTS.pop("cost", None)


def _match_case(src: str, out: str) -> str:
    return out[:1].upper() + out[1:] if src[:1].isupper() else out


# ------------------------------------------------------------------ texto
_TOKEN = re.compile(r"[A-Za-zÀ-ÿ]+(?:['’][A-Za-z]+)*|\d+(?:[.,:]\d+)*%?|[^\sA-Za-zÀ-ÿ\d]")


def tokenize(text: str):
    return [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(text)]


def sentences(text: str):
    """Oraciones con su posición (inicio, fin, texto)."""
    out = []
    masked = re.sub(r"\b(Dr|Mr|Mrs|Ms|Prof|St|Fig|No|vs|etc|al|approx|Jr|Sr|Inc|Ltd|Co)\.", lambda m: m.group(1) + "§", text)
    masked = re.sub(r"\b(e\.g|i\.e|a\.m|p\.m)\.", lambda m: m.group().replace(".", "§"), masked)
    masked = re.sub(r"(?<=\d)\.(?=\d)", "§", masked)
    for m in re.finditer(r"[^.!?\n]+(?:[.!?]+|$)", masked):
        s = text[m.start():m.end()]
        lead = len(s) - len(s.lstrip())
        body = s.strip()
        if re.search(r"[A-Za-z]", body):
            out.append((m.start() + lead, m.start() + lead + len(body), body))
    return out


class Review:
    def __init__(self, text: str):
        self.text = text
        self.issues: list[dict] = []
        self._spans: list[tuple[int, int]] = []

    def add(self, kind, level, start, end, fix, why):
        # una sola observación por tramo de texto (la primera regla gana)
        for a, b, k in self._spans:
            if start < b and end > a and (k == kind or kind == ORTO or k == ORTO):
                return
        self._spans.append((start, end, kind))
        self.issues.append({"kind": kind, "level": level, "start": start, "end": end,
                            "text": self.text[start:end], "fix": fix, "why": why})


def _rx(review: Review, pattern: str, kind: str, level: str, fix, why, flags=re.I):
    for m in re.finditer(pattern, review.text, flags):
        f = fix(m) if callable(fix) else fix
        w = why(m) if callable(why) else why
        if f is False:
            continue
        review.add(kind, level, m.start(), m.end(), f, w)


def _check_phrases(r: Review):
    W = r"\b"
    rules = [
        # (patrón, tipo, nivel, corrección, explicación)
        (r"\b(I|you|we|they|he|she)\s+(have|has|had)\s+(\d+|\w+teen|twenty[-\w]*|thirty[-\w]*|forty[-\w]*|fifty[-\w]*|sixty[-\w]*)\s+years\b(?:\s+old)?",
         GRAM, ERROR, lambda m: f"{_subj(m.group(1))} {_be(m.group(1), m.group(2))} {m.group(3)} years old",
         "La edad se dice con **to be**, no con have: «I am 35 years old» (tengo 35 años)."),
        (r"\b(am|is|are|'m|'s|'re)\s+agree\b", GRAM, ERROR, "agree",
         "**Agree** es un verbo: «I agree» (estoy de acuerdo), no «I am agree»."),
        (r"\bI\s+(?:am|'m)\s+born\b", GRAM, ERROR, "I was born", "Nacer se dice en pasado: **I was born** in…"),
        (r"\b(I|he|she|we|they)\s+born\b", GRAM, ERROR, lambda m: f"{m.group(1)} {'was' if m.group(1).lower() in ('i','he','she') else 'were'} born",
         "Nacer es **was/were born**: falta el verbo to be."),
        (r"\b(I|you|we|they|he|she|it)\s+(have|has)\s+(hungry|thirsty|cold|hot|sleepy|afraid|fear)\b", GRAM, ERROR,
         lambda m: f"{_subj(m.group(1))} {_be(m.group(1), 'is')} {'afraid' if m.group(3).lower() in ('fear', 'afraid') else m.group(3)}",
         "En inglés el hambre, la sed, el frío o el miedo van con **to be**: «I am hungry» (tengo hambre)."),
        (r"\bpeople\s+(is|was|has)\b", GRAM, ERROR,
         lambda m: "people " + {"is": "are", "was": "were", "has": "have"}[m.group(1).lower()],
         "**People** es plural (personas): people **are**, people **have**."),
        (r"\bthere\s+(is|was|'s)\s+((?:\d+|two|three|four|five|six|seven|eight|nine|ten|many|several|some|a lot of|lots of)\s+[A-Za-z]+s)\b",
         GRAM, ERROR, lambda m: f"there {'are' if m.group(1).lower() in ('is', chr(39)+'s') else 'were'} {m.group(2)}",
         "Con un sustantivo en plural se usa **there are / there were**."),
        (r"\bthere\s+(are|were)\s+(a|an|one)\s+\w+", GRAM, ERROR,
         lambda m: f"there {'is' if m.group(1).lower() == 'are' else 'was'} {m.group(2)} " + m.group(0).split()[-1],
         "Con un sustantivo en singular se usa **there is / there was**."),
        (r"\b(don't|doesn't|didn't|can't|won't|isn't|aren't|wasn't|weren't|haven't|hasn't)\s+(never|nothing|nobody|nowhere)\b",
         GRAM, ERROR, lambda m: {"never": "never", "nothing": "anything", "nobody": "anybody", "nowhere": "anywhere"}[m.group(2).lower()]
         if m.group(2).lower() == "never" else m.group(1) + " " + {"nothing": "anything", "nobody": "anybody", "nowhere": "anywhere"}[m.group(2).lower()],
         "En inglés no se usan dos negaciones: «I never…» o «I don't… anything»."),
        (r"\bmore\s+(better|worse|bigger|smaller|faster|cheaper|easier|harder|longer|shorter|older|newer|higher|lower|larger)\b",
         GRAM, ERROR, lambda m: m.group(1), "El comparativo ya está formado con -er (o es irregular): no lleva «more»."),
        (r"\bmost\s+(best|worst|biggest|smallest|fastest|cheapest|easiest|largest|highest|lowest)\b",
         GRAM, ERROR, lambda m: m.group(1), "El superlativo ya está formado: no lleva «most»."),
        (r"\bmore\s+(" + "|".join(SHORT_ADJ | set(IRREG_CMP)) + r")\b", GRAM, ERROR,
         lambda m: _cmp(m.group(1)), "Los adjetivos cortos forman el comparativo con **-er**: bigger, cheaper, easier (good → better)."),
        (r"\bthe\s+most\s+(" + "|".join(SHORT_ADJ) + r")\b", GRAM, ERROR,
         lambda m: "the " + _sup(m.group(1)), "Los adjetivos cortos forman el superlativo con **-est**: the biggest, the cheapest."),
        (r"\b(\w+er|more\s+\w+|less\s+\w+|better|worse)\s+that\b", GRAM, ERROR,
         lambda m: m.group(1) + " than" if (m.group(1).lower().startswith(("more ", "less ")) or m.group(1).lower() in ("better", "worse")
                                           or m.group(1).lower()[:-2] in SHORT_ADJ or m.group(1).lower()[:-3] in SHORT_ADJ
                                           or m.group(1).lower().endswith(("ier",))) else False,
         "En las comparaciones «que» se dice **than**: bigger than, more efficient than."),
        (r"\b(in|at)\s+(" + "|".join(DAYS) + r")s?\b", GRAM, ERROR, lambda m: "on " + m.group(0).split()[-1],
         "Con los días de la semana se usa **on**: on Monday, on Fridays."),
        (r"\b(on|at)\s+(" + "|".join(MONTHS) + r")\b(?!\s+\d)", GRAM, ERROR, lambda m: "in " + m.group(2),
         "Con los meses se usa **in**: in July (pero on July 5th, con día)."),
        (r"\b(on|at)\s+((?:19|20)\d\d)\b", GRAM, ERROR, lambda m: "in " + m.group(2), "Con los años se usa **in**: in 2024."),
        (r"\b(in|on)\s+(\d{1,2}(?::\d\d)?\s*(?:o'clock|a\.?m\.?|p\.?m\.?))", GRAM, ERROR, lambda m: "at " + m.group(2),
         "Con la hora exacta se usa **at**: at 8 o'clock, at 3 p.m."),
        (r"\bin\s+the\s+night\b", GRAM, ERROR, "at night", "Expresión fija: **at night** (en la noche)."),
        (r"\b(on|at)\s+the\s+(morning|afternoon|evening)\b", GRAM, ERROR, lambda m: "in the " + m.group(2),
         "Partes del día con **in**: in the morning, in the afternoon (pero at night)."),
        (r"\bsince\s+((?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|many|several|a few)\s+(?:years?|months?|weeks?|days?|hours?))\b",
         GRAM, ERROR, lambda m: "for " + m.group(1),
         "Para una duración se usa **for** (for ten years); **since** va con el punto de inicio (since 2015)."),
        (r"\bbefore\s+((?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|many|several|a few)\s+(?:years?|months?|weeks?|days?|hours?))\b",
         GRAM, AVISO, lambda m: m.group(1) + " ago", "Para decir «hace + tiempo» se usa **ago** al final: two years ago."),
        (r"\bevery\s+(days|weeks|months|years|mondays)\b", GRAM, ERROR, lambda m: "every " + m.group(1)[:-1],
         "**Every** va con singular: every day, every week."),
        (r"\b(a|an)\s+(information|advice|equipment|furniture|evidence|knowledge|feedback|software|homework|luggage|news)\b(?=\s*(?:[.,;:!?]|$|and\b|or\b|to\b|for\b|about\b|on\b|from\b|with\b|that\b|which\b|is\b|was\b))",
         GRAM, ERROR, lambda m: ("a piece of " if m.group(2).lower() in ("information", "advice", "evidence", "news", "equipment", "furniture") else "some ") + m.group(2),
         "Es un sustantivo incontable: no lleva a/an. Usa **some** o **a piece of**."),
        (r"\ba\s+research\b", VOCAB, AVISO, "a study / some research",
         "**Research** es incontable: «a study», «a research project» o «some research»."),
        (r"\bresearches\b", VOCAB, AVISO, "studies / research",
         "Como sustantivo, **research** no lleva plural; para «investigaciones» usa **studies**."),
        (r"\bdespite\s+(?:of\s+)?(?=(I|you|he|she|it|we|they|the\s+\w+\s+(?:is|was|are|were))\b)", GRAM, ERROR,
         "although", "**Despite** va con un sustantivo (despite the rain); con una oración usa **although**."),
        (r"\bdespite\s+of\b", GRAM, ERROR, "despite / in spite of", "Se dice **despite** o **in spite of** (nunca «despite of»)."),
        (r"\bbecause\s+of\s+(?=(I|you|he|she|we|they)\b)", GRAM, ERROR, "because",
         "**Because of** va con sustantivo; con una oración (sujeto + verbo) usa **because**."),
        (r"\bdue\s+to\s+(?=(I|you|he|she|we|they)\s+\w+)", GRAM, ERROR, "because",
         "**Due to** va con sustantivo; con una oración usa **because**."),
        (r"\bexplain\s+(me|us|him|her|them)\b", VOCAB, ERROR, lambda m: "explain to " + m.group(1),
         "Se dice **explain to** someone: «Can you explain it to me?»."),
        (r"\bsay\s+(me|us|him|her|them)\b", VOCAB, ERROR, lambda m: "tell " + m.group(1),
         "Para «decirle a alguien» se usa **tell**: tell me, tell her."),
        (r"\bdiscuss\s+about\b", VOCAB, ERROR, "discuss", "**Discuss** no lleva «about»: discuss the results."),
        (r"\bdepend(s|ed|ing)?\s+of\b", VOCAB, ERROR, lambda m: "depend" + (m.group(1) or "") + " on", "Se dice **depend on**."),
        (r"\binterested\s+(on|for|about)\b", VOCAB, ERROR, "interested in", "Se dice **interested in**."),
        (r"\bmarried\s+with\b", VOCAB, ERROR, "married to", "Se dice **married to** someone."),
        (r"\barrive(s|d)?\s+to\b", VOCAB, ERROR, lambda m: "arrive" + (m.group(1) or "") + " at / in",
         "**Arrive** va con **at** (un lugar: at the airport) o **in** (una ciudad: in Lima)."),
        (r"\bassist(s|ed)?\s+to\b", VOCAB, ERROR, lambda m: "attend" + (m.group(1) or ""),
         "Falso amigo: «asistir a» (una clase, un congreso) es **attend**. Assist = ayudar."),
        (r"\bmake\s+(a\s+)?questions?\b", VOCAB, ERROR, lambda m: "ask " + (m.group(1) or "") + m.group(0).split()[-1],
         "Las preguntas se hacen con **ask**: ask a question."),
        (r"\bdo\s+(a\s+)?mistakes?\b", VOCAB, ERROR, lambda m: "make " + (m.group(1) or "") + m.group(0).split()[-1],
         "Los errores se cometen con **make**: make a mistake."),
        (r"\bmake\s+(sport|sports|exercise)\b", VOCAB, ERROR, lambda m: "do " + m.group(1), "Se dice **do sport / do exercise**."),
        (r"\blisten(s|ed|ing)?\s+(music|the radio|a podcast|the teacher|me|him|her|them|us)\b", VOCAB, ERROR,
         lambda m: "listen" + (m.group(1) or "") + " to " + m.group(2), "**Listen** necesita **to**: listen to music."),
        (r"\bgo(es)?\s+to\s+home\b", VOCAB, ERROR, lambda m: "go" + (m.group(1) or "") + " home", "Se dice **go home** (sin «to»)."),
        (r"\bin\s+the\s+other\s+hand\b", VOCAB, ERROR, "on the other hand", "Expresión fija: **on the other hand**."),
        (r"\baccording\s+with\b", VOCAB, ERROR, "according to", "Se dice **according to**."),
        (r"\bconsist(s|ed)?\s+in\b", VOCAB, ERROR, lambda m: "consist" + (m.group(1) or "") + " of", "Se dice **consist of**."),
        (r"\bthe\s+most\s+of\b", VOCAB, ERROR, "most of", "«La mayoría de» es **most of** (sin «the»)."),
        (r"\bwork(s|ed)?\s+like\s+(a|an)\b", VOCAB, ERROR, lambda m: "work" + (m.group(1) or "") + " as " + m.group(2),
         "Para el cargo se usa **work as** a/an…; «like» significa «al modo de»."),
        (r"\bin\s+the\s+internet\b", VOCAB, ERROR, "on the internet", "Se dice **on the internet**."),
        (r"\bfor\s+to\s+\w+", GRAM, ERROR, lambda m: m.group(0)[4:], "«Para + verbo» es **to + verbo** (sin «for»)."),
        (r"\bhow\s+(?:is|it's)\s+(?:it\s+)?called\b", VOCAB, ERROR, "what is it called",
         "«¿Cómo se llama?» es **What is it called?**"),
        (r"\bactually\b", VOCAB, AVISO, "currently / now (si quisiste decir «actualmente»)",
         "Falso amigo: **actually** significa «en realidad». «Actualmente» es **currently**."),
        (r"\beventually\b", VOCAB, AVISO, "possibly / maybe (si quisiste decir «eventualmente»)",
         "Falso amigo: **eventually** significa «finalmente, con el tiempo», no «quizás»."),
        (r"\b(\w+)\s+\1\b", ESTILO, ERROR, lambda m: m.group(1) if m.group(1).lower() not in ("that", "had", "very", "bye") else False,
         "Palabra repetida."),
        (r",\s*however\s+(?!,)", PUNT, ERROR, ". However, ",
         "**However** une dos oraciones: pon punto (o punto y coma) antes y coma después."),
        (r"[¿¡]", PUNT, ERROR, "", "En inglés no se usan ¿ ni ¡: solo el signo final (? o !)."),
        (r"\s+([,.;:?!])(?!\d)", PUNT, ERROR, lambda m: m.group(1), "Sin espacio antes de la coma, el punto o el signo final."),
        (r"([,;:])(?=[A-Za-z])", PUNT, ERROR, lambda m: m.group(1) + " ", "Después de la coma va un espacio."),
        (r"(?<=[a-z])([.!?])(?=[A-Z][a-z])", PUNT, ERROR, lambda m: m.group(1) + " ", "Después del punto va un espacio."),
    ]
    for pat, kind, level, fix, why in rules:
        _rx(r, pat, kind, level, fix, why)


def _subj(subj: str) -> str:
    return "I" if subj.lower() == "i" else subj


def _be(subj: str, _old: str) -> str:
    s = subj.lower()
    return "am" if s == "i" else ("is" if s in ("he", "she", "it") else "are")


def _cmp(a: str) -> str:
    a = a.lower()
    if a in IRREG_CMP:
        return IRREG_CMP[a]
    if a.endswith("e"):
        return a + "r"
    if a.endswith("y"):
        return a[:-1] + "ier"
    if re.fullmatch(r"[^aeiou]*[aeiou][bdgmnpt]", a):
        return a + a[-1] + "er"
    return a + "er"


def _sup(a: str) -> str:
    c = _cmp(a)
    return {"better": "best", "worse": "worst", "further": "furthest"}.get(c, c[:-2] + "est" if c.endswith("er") else c)


def _check_tokens(r: Review):
    toks = tokenize(r.text)
    words = [(t, s, e, i) for i, (t, s, e) in enumerate(toks)]
    low = [t.lower().replace("’", "'") for t, _, _ in toks]

    def prev(i):
        return low[i - 1] if i > 0 else ""

    def is_start(i):
        return i == 0 or toks[i - 1][0] in ".!?"

    for t, s, e, i in words:
        lw = low[i]
        nxt = low[i + 1] if i + 1 < len(low) else ""
        nxt2 = low[i + 2] if i + 2 < len(low) else ""
        # pronombre i en minúscula
        if t in ("i", "i'm", "i've", "i'd", "i'll"):
            r.add(MAYUS, ERROR, s, e, "I" + t[1:], "El pronombre **I** (yo) siempre va con mayúscula.")
            continue
        # contracciones sin apóstrofo
        if lw in CONTRACT and not (lw == "im" and t == "IM"):
            r.add(ORTO, ERROR, s, e, _match_case(t, CONTRACT[lw]), "A esta contracción le falta el apóstrofo.")
            continue
        # pasados irregulares mal formados
        if lw in BAD_PAST:
            r.add(GRAM, ERROR, s, e, _match_case(t, BAD_PAST[lw]),
                  f"Es un verbo irregular: su pasado es **{BAD_PAST[lw]}**.")
            continue
        if lw in UNCOUNT:
            r.add(GRAM, ERROR, s, e, _match_case(t, UNCOUNT[lw]),
                  f"**{UNCOUNT[lw]}** es incontable en inglés: no lleva plural.")
            continue
        if lw in ADJ_PLURAL and ADJ_PLURAL[lw] and nxt not in ("are", "were", "and"):
            r.add(GRAM, ERROR, s, e, _match_case(t, ADJ_PLURAL[lw]), "Los adjetivos en inglés **no tienen plural**.")
            continue
        # mayúsculas de días, meses, idiomas y nacionalidades
        if t.islower() and lw in PROPER:
            r.add(MAYUS, ERROR, s, e, t.capitalize(), "Días, meses, idiomas y nacionalidades van con mayúscula en inglés.")
            continue
        # verbo to be y concordancia
        if lw == "i" and nxt in ("is", "are"):
            r.add(GRAM, ERROR, s, toks[i + 1][2], t + " am", "Con **I** el verbo to be es **am**.")
            continue
        if lw in ("he", "she", "it") and nxt in ("am", "are") and prev(i) not in AUX_SKIP:
            r.add(GRAM, ERROR, s, toks[i + 1][2], t + " is", f"Con **{lw}** el verbo to be es **is**.")
            continue
        if lw in ("we", "they") and nxt in ("is", "am"):
            r.add(GRAM, ERROR, s, toks[i + 1][2], t + " are", f"Con **{lw}** el verbo to be es **are**.")
            continue
        if lw == "you" and nxt in ("is", "am") and (is_start(i) or prev(i) in SUBJ_PREV):
            r.add(GRAM, ERROR, s, toks[i + 1][2], t + " are", "Con **you** el verbo to be es **are**.")
            continue
        if lw in ("we", "they", "you") and nxt == "was" and (lw != "you" or is_start(i) or prev(i) in SUBJ_PREV):
            r.add(GRAM, ERROR, s, toks[i + 1][2], t + " were", f"Con **{lw}** el pasado de to be es **were**.")
            continue
        if lw in ("he", "she", "i") and nxt == "were" and prev(i) not in ("if", "wish", "as", "were"):
            r.add(GRAM, ERROR, s, toks[i + 1][2], t + " was", f"Con **{t}** el pasado de to be es **was** (were solo con if: If I were…).")
            continue
        # tercera persona: he/she/it + verbo sin -s
        if lw in ("he", "she", "it") and nxt in VERBS and prev(i) not in AUX_SKIP \
                and (lw != "it" or is_start(i) or prev(i) in SUBJ_PREV):
            v = nxt
            r.add(GRAM, ERROR, s, toks[i + 1][2], f"{t} {third(v)}",
                  f"Con **he / she / it** el verbo en presente lleva **-s**: {lw} {third(v)}.")
            continue
        if lw in ("i", "we", "they", "you") and nxt in THIRD and nxt not in VERBS \
                and (lw in ("i", "we", "they") or is_start(i) or prev(i) in SUBJ_PREV) and prev(i) not in AUX_SKIP:
            r.add(GRAM, ERROR, s, toks[i + 1][2], f"{t} {THIRD[nxt]}",
                  f"La **-s** del presente es solo para he / she / it. Con {t} va **{THIRD[nxt]}**.")
            continue
        if lw in ("he", "she", "it") and nxt == "have" and prev(i) not in AUX_SKIP:
            r.add(GRAM, ERROR, s, toks[i + 1][2], f"{t} has", "Con **he / she / it**: **has**.")
            continue
        if lw in ("i", "you", "we", "they") and nxt == "has" and (lw != "you" or is_start(i) or prev(i) in SUBJ_PREV):
            r.add(GRAM, ERROR, s, toks[i + 1][2], f"{t} have", f"Con **{t}** va **have** (has es solo para he / she / it).")
            continue
        # auxiliares: did / does / modales + forma base
        if lw in ("does", "did", "do") and nxt in ("i", "you", "he", "she", "it", "we", "they") and nxt2:
            k = i + 2
            if nxt2 in THIRD and nxt2 not in VERBS:
                r.add(GRAM, ERROR, toks[k][1], toks[k][2], THIRD[nxt2],
                      f"Después de **{lw}** el verbo va en forma base, sin -s: {THIRD[nxt2]}.")
                continue
            if lw == "did" and nxt2 in PASTS and nxt2 not in VERBS:
                r.add(GRAM, ERROR, toks[k][1], toks[k][2], PASTS[nxt2],
                      f"**Did** ya marca el pasado: el verbo vuelve a la forma base ({PASTS[nxt2]}).")
                continue
            if nxt2 in ("am", "is", "are", "was", "were", "can", "will", "must"):
                r.add(GRAM, ERROR, s, e, "", f"Con **{nxt2}** no se usa do/does/did: «{nxt2.capitalize()} {nxt}…?».")
                continue
        if lw == "may" and t[0].isupper() and not is_start(i):
            continue                                       # el mes de mayo
        if lw in NEG_AUX or lw in MODALS:
            if nxt in THIRD and nxt not in VERBS and lw not in ("may",):
                r.add(GRAM, ERROR, toks[i + 1][1], toks[i + 1][2], THIRD[nxt],
                      f"Después de **{lw}** el verbo va en forma base, sin -s.")
                continue
            if lw in ("didn't",) + tuple(MODALS) and nxt in PASTS and nxt not in VERBS and nxt not in ("been",):
                r.add(GRAM, ERROR, toks[i + 1][1], toks[i + 1][2], PASTS[nxt],
                      f"Después de **{lw}** el verbo va en forma base ({PASTS[nxt]}).")
                continue
            if lw in MODALS + ["can't", "cannot", "won't", "shouldn't", "couldn't", "wouldn't", "mustn't"] and nxt == "to" \
                    and not (lw == "would" and False):
                r.add(GRAM, ERROR, s, toks[i + 1][2], t, f"Después de **{lw}** no va «to»: {lw} + verbo.")
                continue
        # want / need / would like + verbo sin to
        if lw in ("want", "wants", "wanted", "need", "needs", "needed", "hope", "hopes", "plan", "plans", "decided", "decide",
                  "like", "likes", "love", "loves", "hate", "hates", "prefer", "prefers") and nxt in CLEAR \
                and prev(i) not in ("a", "the", "would", "'d", "i'd", "you'd", "we'd"):
            if lw.startswith(("like", "love", "hate", "prefer")):
                fix = f"{t} {ing(nxt)} / {t} to {nxt}"
                why = f"Después de **{lw}** la actividad va con **-ing** (o to + verbo): {lw} {ing(nxt)}."
            else:
                fix = f"{t} to {nxt}"
                why = f"Después de **{lw}** se usa **to + verbo**: {lw} to {nxt}."
            r.add(GRAM, ERROR, s, toks[i + 1][2], fix, why)
            continue
        if lw in ("like", "'d", "would") and nxt in CLEAR and prev(i) in ("would", "i", "we", "you", "they", "he", "she") \
                and lw == "like":
            r.add(GRAM, ERROR, s, toks[i + 1][2], f"{t} to {nxt}", "**Would like** va con **to + verbo**: I'd like to go.")
            continue
        if lw in ("enjoy", "enjoys", "enjoyed", "finish", "finished", "avoid", "suggest", "mind") and nxt in CLEAR:
            r.add(GRAM, ERROR, s, toks[i + 1][2], f"{t} {ing(nxt)}", f"Después de **{lw}** el verbo va con **-ing**.")
            continue
        if lw in ("before", "after", "without") and nxt in CLEAR and nxt not in ("be",) and nxt2 not in ("the", "a", "an"):
            r.add(GRAM, AVISO, s, toks[i + 1][2], f"{t} {ing(nxt)}", f"Después de una preposición el verbo va con **-ing**: {lw} {ing(nxt)}.")
            continue
        # a / an
        if lw in ("a", "an") and nxt and re.match(r"[a-z]", nxt) and not (t == "A" and not is_start(i)):
            word = toks[i + 1][0]
            vowel = _vowel_sound(word) if known(word) else None
            if vowel is not None:
                if lw == "a" and vowel:
                    r.add(GRAM, ERROR, s, toks[i + 1][2], _match_case(t, "an") + " " + word,
                          "Antes de una palabra que **suena** a vocal se usa **an**: an engineer, an hour.")
                elif lw == "an" and not vowel:
                    r.add(GRAM, ERROR, s, toks[i + 1][2], _match_case(t, "a") + " " + word,
                          "Antes de una palabra que **suena** a consonante se usa **a**: a university, a European.")
            continue


def _vowel_sound(word: str):
    w = word.lower()
    if not re.match(r"[a-z]", w):
        return None
    if word.isupper() and len(word) > 1:              # siglas: an MBA, a USB
        return word[0] in "AEFHILMNORSX"
    if w.startswith(("hour", "honest", "honor", "honour", "heir")):
        return True
    if w.startswith(("uni", "use", "usu", "uti", "eu", "one", "once", "ubiq", "uran", "ufo", "uk")):
        return False
    return w[0] in "aeiou"


def _check_sentences(r: Review):
    for s0, s1, body in sentences(r.text):
        first = re.match(r"[A-Za-zÀ-ÿ']+", body)
        if not first:
            continue
        fw = first.group()
        lfw = fw.lower()
        question = body.rstrip().endswith("?")
        # mayúscula inicial
        if fw[0].islower() and lfw not in ("i",) and not lfw.startswith(("i'",)) and not re.match(r"(e\.g|i\.e|etc)", body):
            r.add(MAYUS, ERROR, s0, s0 + len(fw), fw[0].upper() + fw[1:], "La oración empieza con **mayúscula**.")
        # sujeto omitido
        if lfw == "am":
            r.add(GRAM, ERROR, s0, s0 + len(fw), "I am",
                  "Falta el sujeto: en inglés nunca se omite. «Am Tomás» → **I am Tomás**.")
        elif lfw in ("is", "are", "was", "were") and not question:
            r.add(GRAM, ERROR, s0, s0 + len(fw), f"It {lfw} / He {lfw} / There {lfw}…",
                  "Falta el sujeto (it, he, she, there…). Si es una pregunta, termina con **?**.")
        elif lfw in THIRD and lfw not in VERBS and not question and lfw not in ("does", "has", "is", "was", "goes") \
                and re.match(r"(?i)\w+\s+(in|at|as|on|with|from|very|every|the|a|an|my|his|her|to|coffee|tea)\b", body):
            r.add(GRAM, AVISO, s0, s0 + len(fw), f"He {lfw} / She {lfw}…",
                  "Falta el sujeto: ¿quién? (he, she, it, my brother…). En inglés no se omite.")
        elif lfw in ("has", "have") and not question and re.match(r"(?i)(has|have)\s+(a|an|some|many|two|three|\d+)\b", body):
            r.add(GRAM, AVISO, s0, s0 + len(fw), "There is / There are · I have…",
                  "Falta el sujeto. Si quisiste decir «hay», se dice **there is / there are**.")
        # preguntas sin auxiliar
        if question:
            m = re.match(r"(?i)(what|where|when|why|how|which|who)(\s+\w+)?\s+(I|you|he|she|it|we|they)\s+([a-z']+)", body)
            if m and not m.group(2) and m.group(4).lower() not in ("am", "is", "are", "was", "were", "can", "will", "do", "does", "did") \
                    and m.group(1).lower() != "who":
                subj, verb = m.group(3).lower(), m.group(4).lower()
                aux = "does" if subj in ("he", "she", "it") else "do"
                if verb in PASTS and verb not in VERBS:
                    aux, verb = "did", PASTS[verb]
                elif verb in THIRD and verb not in VERBS:
                    verb = THIRD[verb]
                if verb in VERBS:
                    fix = f"{m.group(1)} {aux} {m.group(3)} {verb}…?"
                    r.add(GRAM, ERROR, s0, s0 + m.end(), fix,
                          "A la pregunta le falta el auxiliar: palabra interrogativa + **do / does / did** + sujeto + verbo.")
            m = re.match(r"(?i)(what|where|when|why|how)\s+(I|you|he|she|it|we|they)\s+(am|is|are|was|were|can|will)\b", body)
            if m:
                r.add(GRAM, ERROR, s0, s0 + m.end(), f"{m.group(1)} {m.group(3)} {m.group(2)}…?",
                      "En la pregunta el verbo va **antes** del sujeto: Where are you…?")
            m = re.match(r"(?i)what\s+(means|mean)\s+(.+?)\?", body)
            if m:
                r.add(GRAM, ERROR, s0, s1, f"What does {m.group(2)} mean?", "«¿Qué significa…?» es **What does … mean?**")
            m = re.match(r"(?i)(I|you|he|she|we|they)\s+(are|is|am)\b", body)
            if m and m.group(1).lower() in ("you", "he", "she", "we", "they"):
                r.add(GRAM, AVISO, s0, s0 + m.end(), f"{m.group(2).capitalize()} {m.group(1).lower()}…?",
                      "En inglés la pregunta invierte el orden: **Are you…?**, no solo la entonación.")
            elif re.match(r"(?i)(you|he|she|we|they)\s+(\w+)\b", body):
                m = re.match(r"(?i)(you|he|she|we|they)\s+(\w+)\b", body)
                v = m.group(2).lower()
                base = THIRD.get(v, v)
                if base in VERBS:
                    aux = "Does" if m.group(1).lower() in ("he", "she") else "Do"
                    r.add(GRAM, AVISO, s0, s0 + m.end(), f"{aux} {m.group(1).lower()} {base}…?",
                          "La pregunta necesita el auxiliar **do / does** al inicio.")
        # presente con una marca de pasado (yesterday, last week, ago…)
        if re.search(r"(?i)\b(" + PAST_HINT + r")\b", body) and not re.search(r"(?i)\b(will|'ll|going to|tomorrow|next|have|has|'ve)\b", body):
            for mm in re.finditer(r"(?i)\b(I|you|we|they|he|she|it)\s+(\w+)\b", body):
                if re.search(r"(?i)\b(did|didn't|do|does|don't|doesn't|can|could|would|should|must|might|may|to)\s+$", body[:mm.start()]):
                    continue
                v = mm.group(2).lower()
                base = v if v in VERBS else THIRD.get(v)
                if base and v not in PASTS:
                    r.add(GRAM, ERROR, s0 + mm.start(2), s0 + mm.end(2), _match_case(mm.group(2), past(base)),
                          f"La oración habla del pasado («{re.search(r'(?i)' + PAST_HINT, body).group()}»): el verbo va en **pasado simple** ({past(base)}).")
        # this / that + plural
        for mm in re.finditer(r"(?i)\b(this|that)\s+([a-z]+s)\b", body):
            noun = mm.group(2).lower()
            after = re.match(r"\s+(\w+)", body[mm.end():])
            verb_after = bool(after and after.group(1).lower() in ("is", "are", "was", "were", "have", "has", "can", "will"))
            before_w = re.search(r"(\w+)\s+$", body[:mm.start()])
            after_prep = bool(before_w and before_w.group(1).lower() in ("at", "of", "in", "on", "with", "for", "see", "buy",
                                                                          "want", "need", "take", "use", "like", "love", "check"))
            if noun.endswith(("ss", "us", "is", "ics", "news", "series", "species")) or not known(noun[:-1]) \
                    or not (verb_after or after_prep):
                continue
            if len(noun) <= 3 or noun in ("this", "thus", "plus", "does", "has", "was", "yes", "his", "its", "always", "perhaps"):
                continue
            if mm.group(1).lower() == "that":               # «so that machines…», «likely that prices…»: conjunción
                before = re.search(r"(\w+)\s+$", body[:mm.start()])
                if before and before.group(1).lower() not in ("at", "of", "in", "on", "with", "for", "see", "buy", "want",
                                                               "need", "take", "use", "like", "love", "check", "open", "close"):
                    continue
            r.add(GRAM, ERROR, s0 + mm.start(), s0 + mm.end(), ("These " if mm.group(1)[0] == "T" else "these ") .strip() + " " + mm.group(2)
                  if mm.group(1).lower() == "this" else _match_case(mm.group(1), "those") + " " + mm.group(2),
                  "Con un sustantivo en plural: **these** (estos) o **those** (esos).")
        # «is my.» → mine
        for mm in re.finditer(r"(?i)\b(is|are|was|were)\s+(my|your|our|their)\s*(?=[.!?]|$)", body):
            pron = {"my": "mine", "your": "yours", "our": "ours", "their": "theirs"}[mm.group(2).lower()]
            r.add(GRAM, ERROR, s0 + mm.start(2), s0 + mm.end(2), pron,
                  f"Sin sustantivo después se usa el pronombre posesivo: «It is **{pron}**» (es mío / tuyo…).")
        # sustantivo singular + don't
        for mm in re.finditer(r"(?i)\b(my|your|his|her|our|their|the|this|that)\s+([a-z]+)\s+(don't|dont|do not)\b", body):
            noun = mm.group(2).lower()
            if not noun.endswith("s") and noun not in ("people", "children", "police", "men", "women", "staff", "team") and noun not in VERBS:
                r.add(GRAM, AVISO, s0 + mm.start(3), s0 + mm.end(3), "doesn't" if mm.group(3).lower() in ("don't", "dont") else "does not",
                      f"«{mm.group(1)} {mm.group(2)}» es una sola persona o cosa (como he / she / it): se usa **doesn't**.")
        mm = re.match(r"(Yes|No)\s+(I|you|he|she|it|we|they)\s+(am|is|are|do|does|did|can|was|were|have|has)\b", body)
        if mm:
            r.add(PUNT, AVISO, s0, s0 + mm.end(), f"{mm.group(1)}, {mm.group(2)} {mm.group(3)}",
                  "En la respuesta corta va una **coma** después de Yes / No: «Yes, I am».")
        # present perfect con un momento terminado
        m = re.search(r"(?i)\b(have|has|'ve)\s+(\w+)\b.*?\b(" + PAST_HINT + r")\b", body)
        if m and (m.group(2).lower() in PASTS or m.group(2).lower().endswith("ed") or m.group(2).lower() == "been"):
            r.add(GRAM, ERROR, s0 + m.start(), s0 + m.end(2), "pasado simple (worked, went…)",
                  f"Con «{m.group(3)}» (momento terminado) se usa el **pasado simple**, no have/has + participio.")
        # duración hasta hoy con presente
        if re.search(r"(?i)\b(since\s+(?:19|20)\d\d|since\s+(?:" + "|".join(m_.capitalize() for m_ in MONTHS) + "|" + "|".join(MONTHS) +
                     r")|for\s+(?:\d+|two|three|four|five|six|seven|eight|nine|ten|many|several|a few)\s+(?:years|months|weeks))\b", body) \
                and not re.search(r"(?i)\b(have|has|'ve|had|'d|ago|was|were|did|will|went|worked|lived|studied)\b", body) \
                and re.search(r"(?i)\b(am|is|are|'m|work|works|live|lives|study|studies|know|knows|teach|teaches|working|living)\b", body):
            r.add(GRAM, AVISO, s0, s1, "I have worked / I have lived… since / for…",
                  "Para algo que empezó antes y **sigue** (since 2015, for ten years) se usa el **present perfect**: I have worked here since 2015.")
        # condicional con will después de if
        m = re.search(r"(?i)\bif\b[^,.;?!]*?\b(will|'ll)\s+(\w+)", body)
        if m and not re.search(r"(?i)\bif\s+you\s+will\s+(excuse|allow)", body):
            r.add(GRAM, ERROR, s0 + m.start(1), s0 + m.end(2), m.group(2),
                  "Después de **if** se usa presente, no will: «If it rains, we **will** cancel».")
        m = re.search(r"(?i)\bif\s+(I|you|he|she|it|we|they)\s+would\s+(\w+)", body)
        if m:
            r.add(GRAM, ERROR, s0 + m.start(), s0 + m.end(), f"if {m.group(1)} + pasado (had, were…)",
                  "En el condicional, **would** va en la otra parte: «If I **had** time, I **would** help».")


def _check_spelling(r: Review):
    sent_starts = {s for s, _, _ in sentences(r.text)}
    for t, s, e in tokenize(r.text):
        if not re.match(r"[A-Za-zÀ-ÿ]", t):
            continue
        lw = t.lower().replace("’", "'")
        if lw == "al" and r.text[max(0, s - 3):s].lower() == "et ":
            continue
        if lw in SPANISH and (t[:1].islower() or s in sent_starts) and lw != "y" or lw == "y" and t == "y":
            r.add(VOCAB, ERROR, s, e, _match_case(t, ES_EN.get(lw, "")),
                  "Esto parece **español**. Escribe todo el texto en inglés.")
            continue
        if len(t) < 2 or known(t):
            continue
        has_accent = any(unicodedata.category(c) == "Mn" for c in unicodedata.normalize("NFD", t))
        if t[:1].isupper():
            if has_accent or s not in sent_starts:
                continue                                    # nombre propio (Tomás, Valdivia…)
            sug = suggest(t)
            if not sug or sug[0].lower() not in _freq():
                continue                                    # al inicio, puede ser un nombre
            r.add(ORTO, AVISO, s, e, " / ".join(sug), "Revisa la ortografía (si es un nombre propio, está bien).")
            continue
        if has_accent:
            r.add(VOCAB, ERROR, s, e, "", "Las palabras en inglés no llevan tilde: ¿es una palabra en español?")
            continue
        sug = suggest(t)
        r.add(ORTO, ERROR, s, e, " / ".join(sug) if sug else "",
              "Esta palabra no está en el diccionario de inglés." + (" ¿Quisiste decir **" + sug[0] + "**?" if sug else ""))


# ------------------------------------------------------------------ requisitos
_NUM = {"una": 1, "un": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6}


def requirements(activity: dict, text: str, n_sentences: int, n_questions: int) -> list[dict]:
    reqs = []
    m = re.search(r"\b(?:(una|dos|tres|cuatro|cinco)\s+(?:o|a|u)\s+)?(una|dos|tres|cuatro|cinco|seis)\s+(oraciones|frases|preguntas)",
                  activity.get("prompt", ""), re.I)
    if m:
        n, what = _NUM[(m.group(1) or m.group(2)).lower()], m.group(3).lower()
        have = n_questions if what == "preguntas" else n_sentences
        noun = ("pregunta" if what == "preguntas" else "oración") if n == 1 else ("preguntas" if what == "preguntas" else "oraciones")
        label = f"Escribe al menos {'una' if n == 1 else n} {noun}"
        reqs.append({"label": label, "ok": have >= n,
                     "detail": f"Escribiste {have}." + ("" if have >= n else (" Las preguntas terminan con «?»." if what == "preguntas"
                                                                              else " Cada oración termina con punto."))})
    for c in activity.get("checks") or []:
        found = []
        ok = True
        if c.get("any_of"):
            found = [p for p in c["any_of"] if contains_phrase(text, p)]
            ok = ok and bool(found)
        if c.get("all_of"):
            miss = [p for p in c["all_of"] if not contains_phrase(text, p)]
            found += [p for p in c["all_of"] if p not in miss]
            ok = ok and not miss
        if c.get("none_of"):
            bad = [p for p in c["none_of"] if contains_phrase(text, p)]
            ok = ok and not bad
        if c.get("min_count"):
            found = [p for p in c.get("phrases", []) if contains_phrase(text, p)]
            ok = ok and len(found) >= int(c["min_count"])
        label = _check_label(c)
        if ok:
            detail = ("Usaste: " + ", ".join(f"«{p.strip()}»" for p in found[:6]) + ".") if found else "Cumplido."
        else:
            pool = c.get("any_of") or c.get("all_of") or c.get("phrases") or []
            detail = c.get("feedback", "")
            if c.get("min_count"):
                detail = f"Usaste {len(found)} de {c['min_count']}" + (": " + ", ".join(f"«{p}»" for p in found) if found else "") + "."
            if pool:
                detail += " Por ejemplo: " + ", ".join(f"«{p.strip()}»" for p in pool[:5]) + "."
        reqs.append({"label": label, "ok": ok, "detail": detail})
    return reqs


def _check_label(c: dict) -> str:
    cid = c.get("id", "")
    if c.get("min_count"):
        return f"Usa al menos {c['min_count']} palabras o expresiones del capítulo"
    if cid in ("estructura", "gram"):
        return "Usa la estructura gramatical del capítulo"
    fb = (c.get("feedback") or "").strip()
    return fb.rstrip(".") if fb else "Requisito de la tarea"


# ------------------------------------------------------------------ revisión completa
def review(text: str, activity: dict | None = None) -> dict:
    activity = activity or {}
    text = text.replace("\r\n", "\n")
    r = Review(text)
    _check_phrases(r)
    _check_tokens(r)
    _check_sentences(r)
    _check_spelling(r)
    stripped = text.rstrip()
    if stripped and stripped[-1] not in ".!?\"')»":
        last = re.search(r"(\S+)$", stripped)
        r.add(PUNT, AVISO, last.start(), last.end(), last.group() + ".", "Termina la última oración con punto (o ? / !).")
    issues = sorted(r.issues, key=lambda x: x["start"])
    sents = sentences(text)
    n_q = text.count("?")
    words = len(re.findall(r"[A-Za-zÀ-ÿ]+(?:'[A-Za-z]+)?", text))
    reqs = requirements(activity, text, len(sents), n_q)
    n_err = sum(1 for i in issues if i["level"] == ERROR)
    reqs.append({"label": "Sin errores claros de gramática, ortografía ni puntuación", "ok": n_err == 0,
                 "detail": "No se detectaron errores claros." if n_err == 0 else
                 f"{n_err} por corregir (marcados en rojo en tu texto)."})
    met = sum(1 for q in reqs if q["ok"])
    return {"issues": issues, "requirements": reqs, "stats": {"words": words, "sentences": len(sents)},
            "score": round(met / len(reqs), 4), "correct": met == len(reqs), "errors": n_err,
            "warnings": sum(1 for i in issues if i["level"] == AVISO)}


def marked_html(text: str, issues: list[dict]) -> str:
    """El texto del alumno con cada observación marcada (seguro para HTML)."""
    import html
    out, pos = [], 0
    for n, i in enumerate(sorted(issues, key=lambda x: x["start"]), 1):
        if i["start"] < pos:
            continue
        out.append(html.escape(text[pos:i["start"]]))
        frag = html.escape(text[i["start"]:i["end"]]) or "&nbsp;"
        out.append(f'<mark class="wr-mark wr-{i["level"]}" title="{html.escape(i["kind"])}">{frag}<sup>{n}</sup></mark>')
        pos = i["end"]
    out.append(html.escape(text[pos:]))
    return "".join(out).replace("\n", "<br>")


def rich_why(text: str) -> str:
    """Explicación segura para HTML con **negrita**."""
    import html
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(text, quote=False))
