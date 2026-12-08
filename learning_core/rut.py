"""RUT chileno (sin Django): limpiar, validar el dígito verificador (módulo 11) y dar formato."""
from __future__ import annotations

import re


class RutError(ValueError):
    pass


def check_digit(body: int) -> str:
    """Dígito verificador de un RUT (módulo 11): 0–9 o K."""
    total, factor = 0, 2
    for d in reversed(str(body)):
        total += int(d) * factor
        factor = 2 if factor == 7 else factor + 1
    dv = 11 - total % 11
    return "0" if dv == 11 else "K" if dv == 10 else str(dv)


def clean(raw: str) -> str:
    """«12.345.678-5», «12345678 5» o «123456785» → «12345678-5». Lanza RutError si no es válido."""
    s = re.sub(r"[^0-9kK]", "", raw or "").upper()
    if len(s) < 2 or not s[:-1].isdigit():
        raise RutError("Escribe el RUT con su dígito verificador, por ejemplo 12.345.678-5.")
    body, dv = int(s[:-1]), s[-1]
    if not 100000 <= body <= 99999999:
        raise RutError("El RUT no tiene un largo válido.")
    if check_digit(body) != dv:
        raise RutError("El dígito verificador no corresponde a ese RUT. Revísalo.")
    return f"{body}-{dv}"


def is_valid(raw: str) -> bool:
    try:
        clean(raw)
    except RutError:
        return False
    return True


def looks_like_rut(raw: str) -> bool:
    """True si el texto parece un RUT (para aceptar el RUT en el ingreso en cualquier formato)."""
    return bool(re.fullmatch(r"\s*\d{1,2}\.?\d{3}\.?\d{3}\s*-?\s*[\dkK]\s*", raw or ""))


def pretty(rut: str) -> str:
    """«12345678-5» → «12.345.678-5»."""
    if not rut or "-" not in rut:
        return rut or ""
    body, dv = rut.split("-")
    return f"{int(body):,}".replace(",", ".") + f"-{dv}"


def masked(rut: str) -> str:
    """Para la verificación pública: «12.345.***-5»."""
    p = pretty(rut)
    if not p:
        return ""
    body, dv = p.rsplit("-", 1)
    return body[:-3] + "***-" + dv
