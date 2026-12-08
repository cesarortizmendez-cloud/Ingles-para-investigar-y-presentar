"""Certificado de avance en PDF (reportlab): página 1 el certificado; página 2 el detalle de capítulos."""
from __future__ import annotations

import io

from django.utils import timezone
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from learning_core import levels as L
from learning_core import rut as R

NAVY = colors.HexColor("#0A3161")
BLUE = colors.HexColor("#1E4FA3")
RED = colors.HexColor("#B22234")
GREEN = colors.HexColor("#12805C")
GREY = colors.HexColor("#5B6478")
LIGHT = colors.HexColor("#E8EFFB")
LEVEL_COLORS = {"PRE": "#8A94A8", "A1": "#4FA3E0", "A2": "#1F7BC2", "B1": "#12805C", "B2": "#0D5E8F", "C1": "#14284B"}

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre"]


def fecha(dt) -> str:
    d = timezone.localtime(dt) if timezone.is_aware(dt) else dt
    return f"{d.day} de {MONTHS[d.month - 1]} de {d.year}"


def _badge(c, x, y, code, size=14):
    w = c.stringWidth(code, "Helvetica-Bold", size) + size * 1.2
    c.setFillColor(colors.HexColor(LEVEL_COLORS.get(code, "#5B6478")))
    c.roundRect(x, y - size * 0.35, w, size * 1.45, size * 0.7, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", size)
    c.drawCentredString(x + w / 2, y, code)
    return w


def _frame(c, W, H):
    c.setFillColor(colors.white)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setStrokeColor(NAVY)
    c.setLineWidth(3)
    c.rect(10 * mm, 10 * mm, W - 20 * mm, H - 20 * mm)
    c.setStrokeColor(RED)
    c.setLineWidth(1)
    c.rect(13 * mm, 13 * mm, W - 26 * mm, H - 26 * mm)
    # franja superior
    stripe = 9 * mm
    x = 13 * mm
    i = 0
    while x < W - 13 * mm:
        c.setFillColor(RED if i % 2 == 0 else colors.white)
        c.rect(x, H - 13 * mm - 2.2 * mm, min(stripe, W - 13 * mm - x), 2.2 * mm, stroke=0, fill=1)
        x += stripe
        i += 1


def _qr(c, url, x, y, size):
    widget = QrCodeWidget(url)
    b = widget.getBounds()
    w, h = b[2] - b[0], b[3] - b[1]
    d = Drawing(size, size, transform=[size / w, 0, 0, size / h, 0, 0])
    d.add(widget)
    renderPDF.draw(d, c, x, y)


def _wrap(c, text, font, size, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if c.stringWidth(test, font, size) <= width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render(cert, verify_url: str) -> bytes:
    buf = io.BytesIO()
    W, H = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle(f"Certificado de avance {cert.code} - Inglés gratis")
    c.setAuthor("Inglés gratis")
    c.setSubject("Certificado de avance")

    # ---------------------------------------------------------------- página 1
    _frame(c, W, H)
    cx = W / 2
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(cx, H - 32 * mm, "INGLÉS GRATIS")
    c.setFillColor(GREY)
    c.setFont("Helvetica", 10)
    c.drawCentredString(cx, H - 38 * mm, "Desde cero hasta el nivel avanzado C1, paso a paso")
    c.setFillColor(NAVY)
    c.setFont("Times-Bold", 30)
    c.drawCentredString(cx, H - 55 * mm, "Certificado de avance")
    c.setFont("Helvetica", 12)
    c.setFillColor(colors.black)
    c.drawCentredString(cx, H - 67 * mm, "Se certifica que")
    c.setFont("Times-Bold", 26)
    c.setFillColor(BLUE)
    c.drawCentredString(cx, H - 80 * mm, cert.full_name)
    c.setFont("Helvetica", 11)
    c.setFillColor(GREY)
    sub = []
    if cert.rut:
        sub.append(f"RUT {R.pretty(cert.rut)}")
    if cert.course_name:
        sub.append(f"Curso: {cert.course_name}")
    if sub:
        c.drawCentredString(cx, H - 87 * mm, "   ·   ".join(sub))

    c.setFillColor(colors.black)
    c.setFont("Helvetica", 12)
    if cert.reached_level:
        line = (f"completó todos los capítulos del nivel {cert.reached_level} ({L.BY_CODE[cert.reached_level]['desc']}) "
                f"y aprobó {cert.chapters_done} de {cert.chapters_total} capítulos del curso.")
    else:
        line = f"aprobó {cert.chapters_done} de {cert.chapters_total} capítulos del curso."
    for i, ln in enumerate(_wrap(c, line, "Helvetica", 12, W - 80 * mm)):
        c.drawCentredString(cx, H - 98 * mm - i * 6 * mm, ln)

    # tres indicadores
    box_w, box_h, gap = 72 * mm, 34 * mm, 8 * mm
    x0 = cx - (3 * box_w + 2 * gap) / 2
    y0 = 62 * mm
    boxes = [
        ("Avance del curso", f"{cert.progress_pct} %", f"{cert.chapters_done} de {cert.chapters_total} capítulos"),
        ("Puntaje de ejercicios", f"{cert.avg_score} %" if cert.avg_score is not None else "-",
         "aciertos en el primer intento"),
        ("Nivel estimado (prueba)", cert.test_level and L.BY_CODE[cert.test_level]["label"] or "-",
         f"{cert.test_total}/990 · L {cert.test_listening} · R {cert.test_reading}" if cert.test_total else
         "sin prueba de nivel rendida"),
    ]
    for i, (title, big, small) in enumerate(boxes):
        x = x0 + i * (box_w + gap)
        c.setFillColor(LIGHT)
        c.roundRect(x, y0, box_w, box_h, 4 * mm, stroke=0, fill=1)
        c.setFillColor(GREY)
        c.setFont("Helvetica", 9)
        c.drawCentredString(x + box_w / 2, y0 + box_h - 7 * mm, title.upper())
        if i == 2 and cert.test_level:
            bw = c.stringWidth(big, "Helvetica-Bold", 18) + 18 * 1.2
            _badge(c, x + box_w / 2 - bw / 2, y0 + 13 * mm, big, 18)
        else:
            c.setFillColor(NAVY)
            c.setFont("Helvetica-Bold", 22)
            c.drawCentredString(x + box_w / 2, y0 + 13 * mm, big)
        c.setFillColor(GREY)
        c.setFont("Helvetica", 8.5)
        c.drawCentredString(x + box_w / 2, y0 + 5 * mm, small)

    # niveles
    levels = cert.detail.get("levels", [])
    lx = cx - 120 * mm
    c.setFont("Helvetica", 9)
    c.setFillColor(GREY)
    c.drawString(lx, 52 * mm, "Capítulos aprobados por nivel:")
    x = lx + 48 * mm
    for lv in levels:
        w = _badge(c, x, 52 * mm, lv["code"], 9)
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 9)
        txt = f"{lv['done']}/{lv['count']}" if lv["count"] else "en preparación"
        c.drawString(x + w + 1.5 * mm, 52 * mm, txt)
        x += w + c.stringWidth(txt, "Helvetica", 9) + 8 * mm

    # pie: fecha, código, QR
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 10)
    c.drawString(24 * mm, 36 * mm, f"Emitido el {fecha(cert.issued_at)}")
    if cert.test_date:
        c.setFillColor(GREY)
        c.setFont("Helvetica", 8.5)
        c.drawString(24 * mm, 31 * mm, f"{cert.test_name} rendida el {fecha(cert.test_date)}.")
    c.setFillColor(GREY)
    c.setFont("Helvetica", 7.5)
    note = ("Los niveles siguen la escala MCER; el puntaje 10-990 es una estimación tipo TOEIC Listening & Reading "
            "hecha con preguntas propias del curso. No es un certificado oficial de ETS ni de otra institución.")
    for i, ln in enumerate(_wrap(c, note, "Helvetica", 7.5, 160 * mm)):
        c.drawString(24 * mm, 24 * mm - i * 3.6 * mm, ln)
    qr = 30 * mm
    _qr(c, verify_url, W - 24 * mm - qr, 20 * mm, qr)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(W - 24 * mm - qr - 4 * mm, 40 * mm, f"Código: {cert.code}")
    c.setFillColor(GREY)
    c.setFont("Helvetica", 8)
    c.drawRightString(W - 24 * mm - qr - 4 * mm, 35 * mm, "Verifícalo en:")
    c.drawRightString(W - 24 * mm - qr - 4 * mm, 31 * mm, verify_url)

    if cert.revoked:
        c.saveState()
        c.setFillColor(colors.Color(0.7, 0.13, 0.2, alpha=0.25))
        c.setFont("Helvetica-Bold", 90)
        c.translate(cx, H / 2)
        c.rotate(20)
        c.drawCentredString(0, 0, "ANULADO")
        c.restoreState()
    c.showPage()

    # ---------------------------------------------------------------- página 2: detalle
    approved = cert.detail.get("approved", [])
    if approved:
        y = H - 22 * mm
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(20 * mm, y, f"Detalle de capítulos aprobados · {cert.full_name} · código {cert.code}")
        y -= 9 * mm
        col_w = (W - 40 * mm) / 2
        col = 0
        top = y
        for ch in approved:
            if y < 18 * mm:
                col += 1
                y = top
                if col > 1:
                    c.showPage()
                    col, y = 0, H - 22 * mm
                    top = y
            x = 20 * mm + col * col_w
            w = _badge(c, x, y, ch["level"], 7.5)
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 9)
            score = f"{round(ch['score'] * 100)} %" if ch.get("score") is not None else "-"
            title = ch["title"]
            maxw = col_w - w - 30 * mm
            while c.stringWidth(title, "Helvetica", 9) > maxw and len(title) > 10:
                title = title[:-2]
            if title != ch["title"]:
                title = title.rstrip() + "…"
            c.drawString(x + w + 2 * mm, y, f"{ch['n']}. {title}")
            c.drawRightString(x + col_w - 6 * mm, y, score)
            y -= 5.6 * mm
        c.showPage()
    c.save()
    return buf.getvalue()
