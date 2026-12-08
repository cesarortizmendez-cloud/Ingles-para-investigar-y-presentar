"""Pruebas de la lógica pedagógica pura. Se ejecutan sin Django: `pytest tests/`."""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from learning_core import contract, diagnostic, grading, progression, rubrics, scheduler  # noqa: E402
from learning_core.normalize import contains_phrase, normalize, parse_number, word_count  # noqa: E402
from learning_core.presenters import cloze_segments, pick_variant  # noqa: E402

CONTENT = ROOT / "content"


def load(rel):
    return json.loads((CONTENT / rel).read_text(encoding="utf-8"))


def activity(pkg, aid):
    for _l, a in contract.iter_activities(pkg):
        if a["id"] == aid:
            return a
    raise KeyError(aid)


C11 = load("chapters/C11.json")
C01 = load("chapters/C01.json")
DX01 = load("diagnostic/DX01.json")


# ------------------------------------------------------------ contrato
@pytest.mark.parametrize("pkg", [C01, C11, DX01], ids=["C01", "C11", "DX01"])
def test_packages_satisfy_contract(pkg):
    assert contract.validate(pkg) == []


def test_contract_detects_errors():
    broken = json.loads(json.dumps(C11))
    broken["objectives"] = broken["objectives"][:2]
    broken["lessons"][0]["activities"][0]["answer"] = "z"
    broken["lessons"][1]["activities"][3]["gaps"].pop("4")
    errs = contract.validate(broken)
    assert any("entre 3 y 5 objetivos" in e for e in errs)
    assert any("'answer' no está" in e for e in errs)
    assert any("marcadores" in e for e in errs)


def test_course_catalog_has_24_chapters():
    course = load("course.json")
    ids = [c[0] for s in course["stages"] for c in s["chapters"]]
    assert ids == [f"C{i:02d}" for i in range(1, 25)]
    assert all(len(s["chapters"]) == 4 for s in course["stages"])


# ------------------------------------------------------------ normalización
def test_normalize_and_numbers():
    assert normalize("  However,  ") == "however"
    assert normalize("It’s") == "it's"
    assert parse_number("0,5") == 0.5
    assert parse_number("15 %") == 15
    assert parse_number("0.5 pp") == 0.5
    assert parse_number("1.234,5") == 1234.5
    assert parse_number("abc") is None
    assert word_count("The findings suggest that 3.5% is lower.") == 7
    assert contains_phrase("It was associated with higher output", "associated with")
    assert not contains_phrase("It was associatedwith", "associated with")
    assert not contains_phrase("unrandomly", "randomly")


# ------------------------------------------------------------ C11 claves de la especificación (§17)
def test_c11_key_values_from_spec():
    a = activity(C11, "C11.1.a2")
    r = grading.grade(a, {"fields": {"weeks": "8", "out_a": "120", "out_b": "138", "def_a": "4,0", "def_b": "3.5"}})
    assert r.correct and r.score == 1.0
    swapped = grading.grade(a, {"fields": {"weeks": "8", "out_a": "120", "out_b": "138", "def_a": "3.5", "def_b": "4.0"}})
    assert not swapped.correct and swapped.score == pytest.approx(0.6)


def test_c11_percent_vs_percentage_points():
    a = activity(C11, "C11.2.a1")
    assert grading.grade(a, {"fields": {"rel": "15", "pp": "0,5"}}).correct
    # 12,5 es la reducción relativa, no los puntos porcentuales
    r = grading.grade(a, {"fields": {"rel": "15", "pp": "12.5"}})
    assert not r.correct and r.score == 0.5
    # el cálculo real coincide con la clave
    assert (138 - 120) / 120 * 100 == pytest.approx(15)
    assert 4.0 - 3.5 == pytest.approx(0.5)


def test_c11_transfer_and_deferred_numbers_are_consistent():
    assert (12 - 9) / 12 * 100 == pytest.approx(activity(C11, "C11.D.a1")["fields"][0]["answer"])
    assert 3.2 - 3.0 == pytest.approx(activity(C11, "C11.D.a1")["fields"][1]["answer"])
    assert (150 - 120) / 120 * 100 == pytest.approx(activity(C11, "C11.4.a6")["fields"][0]["answer"])
    assert (6 - 4) / 6 == pytest.approx(1 / 3)


def test_choice_with_evidence():
    a = activity(C11, "C11.1.a1")
    full = grading.grade(a, {"option": "b", "evidence": ["s1", "s3"]})
    assert full.correct and full.score == 1.0
    no_ev = grading.grade(a, {"option": "b", "evidence": []})
    assert not no_ev.correct and no_ev.score == 0.6
    wrong_ev = grading.grade(a, {"option": "b", "evidence": ["s2"]})
    assert wrong_ev.score == 0.6
    wrong = grading.grade(a, {"option": "a", "evidence": ["s3"]})
    assert wrong.score == 0.4 and "aleatoriamente" in wrong.feedback[0]


def test_choice_requires_justification():
    a = activity(C11, "C11.1.a3")
    assert grading.grade(a, {"option": "b"}).status == grading.INCOMPLETE
    r = grading.grade(a, {"option": "b", "justification": "the lines were not random"})
    assert r.status == grading.GRADED and r.correct


def test_cloze_near_feedback():
    a = activity(C11, "C11.2.a4")
    r = grading.grade(a, {"gaps": {"1": "whereas", "2": "Respectively", "3": "However,", "4": "prove"}})
    assert r.score == 0.75
    assert any("demasiado fuerte" in f for f in r.feedback)


def test_short_text_recall_and_near():
    a = activity(C11, "C11.4.a1")
    assert grading.grade(a, {"text": "Was associated with"}).correct
    r = grading.grade(a, {"text": "caused"})
    assert not r.correct and "causalidad" in r.feedback[0]


def test_ordering():
    a = activity(C01, "C01.2.a3")
    assert grading.grade(a, {"order": ["w1", "w2", "w3", "w4", "w5"]}).correct
    r = grading.grade(a, {"order": ["w1", "w2", "w3", "w5", "w4"]})
    assert r.score == 0.6 and not r.correct
    assert grading.grade(a, {"order": ["w1", "w1", "w3", "w4", "w5"]}).status == grading.INCOMPLETE


def test_listening_mixed_questions():
    a = activity(C01, "C01.3.a1")
    r = grading.grade(a, {"questions": {"q1": {"option": "a"}, "q2": {"option": "b"}, "q3": {"fields": {"n": "14"}}}})
    assert r.correct and r.score == 1.0
    r2 = grading.grade(a, {"questions": {"q1": {"option": "a"}, "q2": {"option": "b"}, "q3": {"fields": {"n": "40"}}}})
    assert not r2.correct and r2.score == pytest.approx(2 / 3, abs=1e-3)
    assert grading.grade(a, {"questions": {}}).status == grading.INCOMPLETE


def test_dictation():
    a = activity(C11, "C11.3.a3")
    assert grading.grade(a, {"text": "However the lines were not randomly assigned to the procedures"}).correct
    r = grading.grade(a, {"text": "However the lines were not random assigned to the procedure"})
    assert not r.correct and r.feedback


def test_open_text_feedback_is_capped_and_labeled():
    a = activity(C11, "C11.4.a2")
    r = grading.grade(a, {"text": "The new procedure caused an increase and this proves everything about the lines."})
    assert r.status == grading.GRADED  # práctica sin rúbrica: puntaje = requisitos cumplidos
    assert len(r.feedback) <= grading.MAX_FEEDBACK
    assert grading.WRITING_NOTICE in r.notices
    assert r.correct is False and r.score < 1
    good = grading.grade(a, {"text": "The revised procedure was associated with 15% higher output, but the lines were not randomly assigned."})
    assert good.correct is True and good.score == 1
    assert good.details["writing"]["issues"] == []


def test_open_text_has_no_word_limit_and_reviews_grammar_and_spelling():
    a = {"id": "x", "type": "open_text", "prompt": "Escribe tres oraciones: saluda, di tu nombre y de dónde eres.",
         "min_words": 40, "checks": [{"id": "estructura", "any_of": ["my name is", "i am", "i'm"], "feedback": "Usa la estructura."}]}
    ok = grading.grade(a, {"text": "Hello. My name is Ana. I am from Chile."})       # 9 palabras: no se exige un mínimo
    assert ok.correct is True and ok.score == 1
    bad = grading.grade(a, {"text": "hello. Mi name is Ana and i have 30 years. She work in a bank, I am enginner"})
    rev = bad.details["writing"]
    kinds = {(i["kind"], i["text"]) for i in rev["issues"]}
    assert ("gramática", "i have 30 years") in kinds and ("gramática", "She work") in kinds
    assert ("ortografía", "enginner") in kinds and ("vocabulario", "Mi") in kinds and ("mayúsculas", "hello") in kinds
    assert next(i for i in rev["issues"] if i["text"] == "enginner")["fix"].startswith("engineer")
    assert bad.correct is False and 0 < bad.score < 1
    assert [q["ok"] for q in rev["requirements"]] == [True, True, False]   # 3 oraciones · estructura · sin errores


def test_writing_review_has_no_false_alarms_on_correct_english():
    from learning_core import writing
    text = ("Good morning, everyone. My name is Carla and I work as a lecturer at the University of Santiago. "
            "Last year we collected data from 40 companies. Our results suggest that training may reduce errors. "
            "However, the sample was small. If we had more funding, we would hire a technician. "
            "I have worked here since 2015. Where do you live? What does she do? Who called you? "
            "Dr. Rojas arrived at 3 p.m. and the meeting was held online. Smith et al. (2023) found that noise reduced "
            "concentration. The costs fell by 2.5 percentage points from May to October. I work as a software engineer.")
    assert writing.review(text)["issues"] == []


def test_oral_without_mic_is_pending_not_passed():
    a = activity(C11, "C11.5.a1")
    r = grading.grade(a, {"no_mic": True})
    assert r.status == grading.PENDING_EVIDENCE and r.score is None
    r2 = grading.grade(a, {"recording_id": 5, "transcript": "Line B produced 138 units. The findings suggest the procedure may help, but teams had different experience."})
    assert r2.status == grading.PENDING_RUBRIC and r2.score is None
    assert grading.TRANSCRIPT_ONLY_NOTICE in r2.notices


# ------------------------------------------------------------ rúbricas
def test_rubric_weights_sum_100():
    for code, spec in rubrics.RUBRICS.items():
        assert sum(w for _c, _n, w in spec["criteria"]) == 100, code


def test_rubric_total_and_essentials():
    all3 = {c: 3 for c, _n, _w in rubrics.criteria("oral")}
    ev = rubrics.evaluate("oral", all3)
    assert ev["total"] == 75 and ev["passed"]
    weak = dict(all3, intelligibility=1, fluency=4, resources=4)
    ev2 = rubrics.evaluate("oral", weak)
    assert ev2["total"] == pytest.approx(25 * .75 + 20 * .75 + 20 * .25 + 20 + 15)
    assert not ev2["passed"] and ev2["essential_below_min"] == ["intelligibility"]
    with pytest.raises(rubrics.RubricError):
        rubrics.total("oral", {"task": 3})


# ------------------------------------------------------------ repaso espaciado
def test_scheduler_intervals():
    t = date(2026, 11, 5)
    assert scheduler.first_due(t) == (0, t + timedelta(days=1))
    assert scheduler.next_review(0, True, False, t) == (1, t + timedelta(days=3))
    assert scheduler.next_review(3, True, False, t) == (4, t + timedelta(days=30))
    assert scheduler.next_review(4, True, False, t) == (4, t + timedelta(days=30))
    assert scheduler.next_review(2, True, True, t) == (2, t + timedelta(days=1))
    assert scheduler.next_review(3, False, False, t) == (0, t + timedelta(days=1))


def test_plan_day_caps_and_redistributes():
    t = date(2026, 11, 5)
    items = [scheduler.Item(f"k{i}", t - timedelta(days=i % 5)) for i in range(45)]
    items.append(scheduler.Item("block", t, blocking=True))
    today, moved = scheduler.plan_day(items, t, cap=20, future_load={t + timedelta(days=1): 15})
    assert len(today) == 20 and today[0].key == "block"
    assert len(moved) == 26
    per_day = {}
    for m in moved:
        per_day[m.due] = per_day.get(m.due, 0) + 1
    assert per_day[t + timedelta(days=1)] == 5  # 15 ya agendados + 5 = tope 20
    assert all(m.due > t for m in moved)


# ------------------------------------------------------------ cierre de capítulo
def test_chapter_states():
    t = date(2026, 11, 5)
    passed = {"passed": True, "total": 80}
    base = dict(opened=True, attempts=5, provisional_on=None, deferred=None, today=t)
    assert progression.chapter_state(opened=False, attempts=0, check=None, task=None,
                                     provisional_on=None, deferred=None, today=t)["state"] == "no_iniciado"
    assert progression.chapter_state(**dict(base, attempts=0), check=None, task=None)["state"] == "abierto"
    assert progression.chapter_state(**base, check=0.7, task=passed)["state"] == "practicado"
    s = progression.chapter_state(**base, check=0.8, task=passed)
    assert s["state"] == "aprobado_provisional" and not s["deferred_available"]
    later = t + timedelta(days=8)
    ok = progression.chapter_state(opened=True, attempts=9, check=0.8, task=passed,
                                   provisional_on=t, deferred=0.75, today=later)
    assert ok["state"] == "consolidado"
    fail = progression.chapter_state(opened=True, attempts=9, check=0.8, task=passed,
                                     provisional_on=t, deferred=0.5, today=later)
    assert fail["state"] == "aprobado_provisional" and fail["recovery_needed"]


def test_check_ratio_uses_all_items():
    assert progression.check_ratio({"a": 1, "b": 0.5}, ["a", "b"]) == 0.75
    assert progression.check_ratio({"a": 1}, ["a", "b"]) is None


def test_c11_check_threshold_reachable():
    checks = [a["id"] for _l, a in contract.iter_activities(C11) if a.get("role") == "check"]
    assert len(checks) == 5  # 4/5 = 80 %: un error aún permite aprobar
    scores = {c: 1.0 for c in checks}
    scores[checks[0]] = 0.0
    assert progression.check_ratio(scores, checks) == pytest.approx(0.8)


# ------------------------------------------------------------ diagnóstico
def test_diagnostic_confidence_and_insufficient_sample():
    ev = [{"skill": "reading", "kind": "auto", "score": s} for s in (1, 1, 0, 1, 1)]
    ev += [{"skill": "writing", "kind": "self", "score": 0.75}]
    ev += [{"skill": "listening", "kind": "auto", "score": 1}]
    est = diagnostic.estimate(ev)
    assert est["reading"]["level"] == "B1+ o superior" and est["reading"]["confidence"] == "media"
    assert est["writing"]["confidence"] == "baja" and est["writing"]["request_more"]
    assert est["listening"]["confidence"] == "insuficiente" and est["listening"]["level"] is None
    assert est["speaking"]["confidence"] == "insuficiente"
    rec = diagnostic.recommend(est)
    assert "speaking" in rec["pending_evidence"]


def test_diagnostic_detects_a2_gap():
    ev = [{"skill": "lexis_grammar", "kind": "auto", "score": s} for s in (0, 0, 1, 0)]
    est = diagnostic.estimate(ev)
    assert est["lexis_grammar"]["level"] == "A2 (posible brecha)"
    rec = diagnostic.recommend(est)
    assert rec["reinforcement"] == ["lexis_grammar"] and rec["start_day"] == 1 and rec["base_first"] is True
    assert diagnostic.base_first(["speaking"]) is False and diagnostic.base_first(["speaking", "writing"]) is True
    assert rec["plan_focus"] == [{"skill": "lexis_grammar", "block": "🔤 Vocabulario y 🧩 Gramática"}]


# ------------------------------------------------------------ presentación
def test_cloze_segments():
    segs = cloze_segments("A [[1]] B [[2]].")
    assert segs == [{"text": "A "}, {"gap": "1"}, {"text": " B "}, {"gap": "2"}, {"text": "."}]


def test_pick_variant_by_specialty():
    acts = C11["lessons"][5]["activities"]
    chosen = pick_variant(acts, "informatica")
    assert [a["id"] for a in chosen] == ["C11.6.a1t", "C11.6.a2"]
    assert pick_variant(acts, "otra")[0]["id"] == "C11.6.a1i"


# ------------------------------------------------------------ plan de 40 días
from learning_core import plan  # noqa: E402

DAYS = [load(f"days/D{i:02d}.json") for i in range(1, 41)]
PLAN = load("plan40.json")


def test_forty_days_satisfy_contract():
    assert len(DAYS) == 40
    for d in DAYS:
        assert contract.validate(d) == [], d["id"]
    assert [d["day"] for d in PLAN["days"]] == list(range(1, 41))
    types = [d["day_type"] for d in DAYS]
    assert types.count("repaso") == 5 and types[-1] == "final"


def test_plan_vocabulary_is_unique_and_sized():
    forms = [lx["form"].lower() for d in DAYS for lx in d["language_focus"]["lexis"]]
    assert len(forms) == 34 * 12
    assert len(set(forms)) == len(forms)


def test_vocab_cloze_answers_come_from_the_day_list():
    for d in DAYS:
        if d["day_type"] != "aprendizaje":
            continue
        forms = {lx["form"].lower() for lx in d["language_focus"]["lexis"]}
        cloze = d["lessons"][0]["activities"][0]
        for gap in cloze["gaps"].values():
            assert gap["accept"][0].lower() in forms


def test_every_vocab_item_is_gradable():
    d = DAYS[0]
    lx = d["language_focus"]["lexis"][0]
    acts = [a for a in d["lessons"][0]["activities"] if a["type"] == "short_text"]
    a = acts[0]
    assert grading.grade(a, {"text": a["accept"][0].upper()}).correct


def test_min_count_check():
    passed, msgs = grading.run_checks([{"id": "v", "min_count": 2, "phrases": ["data", "sample", "average"], "feedback": "x"}],
                                      "The sample average was high.")
    assert passed == ["v"]
    passed, msgs = grading.run_checks([{"id": "v", "min_count": 3, "phrases": ["data", "sample", "average"], "feedback": "x"}],
                                      "The sample was high.")
    assert msgs == ["x"]


def test_day_progress_rules():
    assert plan.day_progress(20, 16, [0.8, 0.7])["done"]
    assert not plan.day_progress(20, 15, [1.0])["done"]
    assert not plan.day_progress(20, 20, [0.5, 0.6])["done"]


def test_calendar_and_streak():
    start = date(2026, 11, 1)
    today = date(2026, 11, 7)
    assert plan.recommended_day(start, today) == 7
    assert plan.recommended_day(start, date(2027, 3, 1)) == 40
    assert plan.recommended_day(None, today) == 1
    cells = plan.calendar(start, today, {1: {"done": True, "started": True}, 2: {"started": True, "done": False}})
    states = [c["state"] for c in cells[:8]]
    assert states == ["completado", "en_curso", "atrasado", "atrasado", "atrasado", "atrasado", "hoy", "pendiente"]
    assert cells[0]["date"] == start and cells[39]["date"] == date(2026, 12, 10)
    dates = {today, today - timedelta(days=1), today - timedelta(days=2), today - timedelta(days=4)}
    assert plan.streak(dates, today) == 3
    assert plan.streak({today - timedelta(days=1)}, today) == 1


# ------------------------------------------------------------ motivación
from learning_core import coach  # noqa: E402


def test_milestones_and_projection():
    ms = coach.milestones(9)
    assert [m["reached"] for m in ms] == [True, True, False, False, False, False, False]
    assert [m["n"] for m in ms if m["next"]] == [14] and ms[2]["missing"] == 5
    start, today = date(2026, 11, 1), date(2026, 11, 7)
    p = coach.projection(start, today, 6)
    assert p["planned_end"] == date(2026, 12, 10) and p["finish"] == date(2026, 12, 10) and p["on_track"]
    late = coach.projection(start, date(2026, 11, 20), 6)
    assert not late["on_track"] and late["delay_days"] == 13
    assert coach.projection(None, today, 0) is None


def test_ring_has_forty_segments():
    segs = coach.ring_segments(["completado"] * 3 + ["pendiente"] * 37)
    assert len(segs) == 40 and segs[0]["state"] == "completado"
    assert segs[0]["d"].startswith("M ") and segs[0]["d"].endswith("Z")


# ------------------------------------------------------------ programas (Base 20 + Plan 40)
def test_programs_codes():
    from learning_core import programs
    assert programs.for_code("B05")["slug"] == "base20"
    assert programs.for_code("D40")["slug"] == "plan40"
    assert programs.for_code("B21") is None and programs.for_code("D41") is None
    assert programs.for_code("C01") is None and programs.for_code("X") is None
    assert programs.day_code("base20", 3) == "B03"


def test_calendar_for_twenty_days():
    from datetime import date
    from learning_core import plan
    cells = plan.calendar(date(2026, 1, 1), date(2026, 1, 25), {}, total=20, prefix="B")
    assert len(cells) == 20 and cells[0]["code"] == "B01"
    assert plan.recommended_day(date(2026, 1, 1), date(2026, 1, 25), 20) == 20
    assert all(c["state"] != "hoy" for c in cells[:19])


# ------------------------------------------------------------ voces por personaje en los audios
def test_dialogue_turns_match_audio_and_have_gender():
    import glob
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "content"
    files = sorted(glob.glob(str(root / "days" / "*.json"))) + [str(root / "chapters" / "C01.json")]
    dialogues = monologues = 0
    for f in files:
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        for lsn in d["lessons"]:
            for a in lsn["activities"]:
                au = a.get("audio") or {}
                if a["type"] != "listening":
                    continue
                if au.get("turns"):
                    dialogues += 1
                    sep = " — " if d["id"] == "C01" else " "
                    assert sep.join(t["text"] for t in au["turns"]) == au["text"], a["id"]
                    assert {t["gender"] for t in au["turns"]} <= {"f", "m"}, a["id"]
                    assert len({t["speaker"] for t in au["turns"]}) >= 2, a["id"]
                    assert all(f'{t["speaker"]}: ' in a["transcript"] for t in au["turns"]), a["id"]
                else:
                    if d["id"][0] in "BD":
                        assert au.get("gender") in ("f", "m"), f"{a['id']}: monólogo sin voz asignada"
                    monologues += 1
    assert dialogues == 22 and monologues >= 30


def test_tomas_male_linda_female():
    import json
    from pathlib import Path
    d = json.loads((Path(__file__).resolve().parents[1] / "content" / "days" / "B01.json").read_text(encoding="utf-8"))
    au = next(a["audio"] for l in d["lessons"] for a in l["activities"] if a["type"] == "listening")
    genders = {t["speaker"]: t["gender"] for t in au["turns"]}
    assert genders == {"Linda": "f", "Tomás": "m"}


# ------------------------------------------------------------ niveles MCER / puntaje tipo TOEIC
def _profile(pcts, n=4):
    from learning_core import levels as L
    ans = []
    for sec in ("listening", "reading"):
        for lvl, p in zip(L.ITEM_LEVELS, pcts):
            k = round(p * n)
            ans += [{"section": sec, "level": lvl, "correct": i < k} for i in range(n)]
    return L.score_test(ans)


def test_level_table_matches_course_scale():
    from learning_core import levels as L
    assert [(lv["code"], lv["total"], lv["min_l"], lv["min_r"]) for lv in L.LEVELS[1:]] == [
        ("A1", (120, 220), 60, 60), ("A2", (225, 545), 110, 115), ("B1", (550, 780), 275, 275),
        ("B2", (785, 940), 400, 385), ("C1", (945, 990), 490, 455)]


def test_profiles_land_on_expected_level():
    expected = {"PRE": [0, 0, 0, 0, 0], "A1": [1, .25, 0, 0, 0], "A2": [1, .75, .25, 0, 0], "B1": [1, 1, .75, .25, 0],
                "B2": [1, 1, 1, .75, .25], "C1": [1, 1, 1, 1, .75]}
    for code, pcts in expected.items():
        r = _profile(pcts)
        assert r["level"]["code"] == code, (code, r["level"])
        assert 5 <= r["listening"]["score"] <= 495 and r["listening"]["score"] % 5 == 0


def test_overall_level_is_the_lowest_section():
    from learning_core import levels as L
    r = L.overall_level(300, 200)             # Listening B1, Reading A2
    assert r["code"] == "A2" and r["by_listening"] == "B1" and r["next"]["reading"] == 75


def test_exit_test_cannot_exceed_measured_levels():
    from learning_core import levels as L
    ans = [{"section": s, "level": lv, "correct": True} for s in ("listening", "reading") for lv in ("A1", "A2", "B1") for _ in range(4)]
    r = L.score_test(ans, max_level="B1")
    assert r["listening"]["score"] == 395 and r["reading"]["score"] == 380 and r["level"]["code"] == "B1"


def test_recommendation_by_level():
    from learning_core import levels as L
    assert L.recommend("PRE")["plan"]["slug"] == "A1"
    assert L.recommend("A1")["plan"]["slug"] == "A2"
    assert L.recommend("A2")["plan"]["slug"] == "B1"
    assert L.recommend("B1")["plan"]["slug"] == "B2"
    rec = L.recommend("B2")
    assert rec["plan"]["slug"] == "C1" and rec["fallback"]["slug"] == "B2"


def test_rut():
    from learning_core import rut
    assert rut.check_digit(12345678) == "5"
    assert rut.clean("12.345.678-5") == "12345678-5"
    assert rut.clean(" 12345678 5 ") == "12345678-5"
    assert rut.clean("123456785") == "12345678-5"
    assert rut.check_digit(10000013) == "K" and rut.clean("10.000.013-k") == "10000013-K"
    assert rut.pretty("12345678-5") == "12.345.678-5" and rut.masked("12345678-5") == "12.345.***-5"
    assert rut.looks_like_rut("12.345.678-5") and not rut.looks_like_rut("ana")
    for bad in ("12.345.678-4", "", "abc", "5"):
        assert not rut.is_valid(bad)


def test_level_catalog():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "content"
    cat = json.loads((root / "niveles.json").read_text(encoding="utf-8"))
    codes = [c for lv in cat["levels"] for c in lv["chapters"]]
    assert [lv["code"] for lv in cat["levels"]] == ["A1", "A2", "B1", "B2", "C1"]
    assert len(codes) == len(set(codes)) == 62
    for c in codes:
        sub = "chapters" if c.startswith("C") else "days"
        data = json.loads((root / sub / f"{c}.json").read_text(encoding="utf-8"))
        assert data["id"] == c
        assert "plan de 40" not in data["title"] and not data["title"].startswith("Día ")


def test_question_bank():
    import json
    from collections import Counter
    from pathlib import Path
    d = json.loads((Path(__file__).resolve().parents[1] / "content" / "levels" / "banco.json").read_text(encoding="utf-8"))
    assert len(d["items"]) == 70 and len({i["id"] for i in d["items"]}) == 70
    per = Counter((i["section"], i["level"]) for i in d["items"])
    assert set(per.values()) == {7}
    for it in d["items"]:
        assert 0 <= it["answer"] < len(it["options"])
        if it["section"] == "listening":
            assert it["turns"] and all(t["gender"] in ("f", "m") for t in it["turns"])
        if it["kind"] in ("oración", "texto"):
            assert it["text"].count("____") == 1
    pos = Counter(it["answer"] for it in d["items"])
    assert max(pos.values()) - min(pos.values()) <= 6       # respuestas repartidas entre A–D
    assert "no es un puntaje oficial" in d["note"]
