"""El curso ya no se organiza por días: las direcciones antiguas llevan al capítulo equivalente."""
from django.http import Http404
from django.shortcuts import redirect

PREFIX = {"plan40": "D", "base20": "B"}
TOTAL = {"plan40": 40, "base20": 20}


def old_calendar(request, program: str = "plan40"):
    level = "A1" if program == "base20" else "B1"
    return redirect(f"/capitulos/#nivel-{level}")


def old_day(request, n: int, program: str = "plan40"):
    if program not in PREFIX or not 1 <= n <= TOTAL[program]:
        raise Http404("Ese día ya no existe: el curso ahora se organiza en capítulos.")
    return redirect("chapter", code=f"{PREFIX[program]}{n:02d}")
