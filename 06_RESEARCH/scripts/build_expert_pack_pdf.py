# -*- coding: utf-8 -*-
"""Build the expert-facing SMC design-lock review pack (PDF).

Non-technical audience: an experienced discretionary trader who does not read
code.  The document teaches the two live trade stories end to end (A and F),
then hands the remaining families (B, C, D, E, outside-POI) as a checklist the
expert can SIGN or CHALLENGE in their own words.

Run:
    python 06_RESEARCH/scripts/build_expert_pack_pdf.py

Output:
    06_RESEARCH/EXPERT_DESIGN_LOCK_PACK.pdf
"""

from __future__ import annotations

import math
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# --------------------------------------------------------------------------- #
# Fonts
# --------------------------------------------------------------------------- #
FONT = "Helvetica"
FONT_B = "Helvetica-Bold"
FONT_I = "Helvetica-Oblique"

_WIN_FONTS = {
    "SMC": ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/ariali.ttf", "C:/Windows/Fonts/arialbi.ttf"),
}
try:
    if all(os.path.exists(p) for p in _WIN_FONTS["SMC"]):
        pdfmetrics.registerFont(TTFont("SMC", _WIN_FONTS["SMC"][0]))
        pdfmetrics.registerFont(TTFont("SMC-Bold", _WIN_FONTS["SMC"][1]))
        pdfmetrics.registerFont(TTFont("SMC-Italic", _WIN_FONTS["SMC"][2]))
        pdfmetrics.registerFont(TTFont("SMC-BoldItalic", _WIN_FONTS["SMC"][3]))
        pdfmetrics.registerFontFamily(
            "SMC", normal="SMC", bold="SMC-Bold",
            italic="SMC-Italic", boldItalic="SMC-BoldItalic",
        )
        FONT, FONT_B, FONT_I = "SMC", "SMC-Bold", "SMC-Italic"
except Exception:  # pragma: no cover - font is cosmetic
    pass

# --------------------------------------------------------------------------- #
# Palette
# --------------------------------------------------------------------------- #
NAVY = colors.HexColor("#1F3864")
BLUE = colors.HexColor("#2E75B6")
LIGHT = colors.HexColor("#DEEAF6")
AMBER = colors.HexColor("#FFF2CC")
GOLD = colors.HexColor("#BF8F00")
GREEN = colors.HexColor("#E2EFDA")
GREEN_D = colors.HexColor("#1E8449")
RED = colors.HexColor("#FCE4E4")
RED_D = colors.HexColor("#C0392B")
GREY = colors.HexColor("#7F7F7F")
LGREY = colors.HexColor("#F2F2F2")
DARK = colors.HexColor("#222222")
WHITE = colors.white


def rgba(hexstr: str, alpha: float) -> colors.Color:
    h = hexstr.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return colors.Color(r, g, b, alpha=alpha)


# --------------------------------------------------------------------------- #
# Paragraph styles
# --------------------------------------------------------------------------- #
def _style(name, size, leading, color=DARK, font=None, **kw):
    return ParagraphStyle(
        name, fontName=font or FONT, fontSize=size, leading=leading,
        textColor=color, **kw,
    )


S_TITLE = _style("title", 30, 34, NAVY, FONT_B, alignment=TA_LEFT)
S_SUB = _style("sub", 13, 18, BLUE, FONT_I)
S_H1 = _style("h1", 19, 23, NAVY, FONT_B, spaceBefore=2, spaceAfter=6)
S_H2 = _style("h2", 13.2, 17, NAVY, FONT_B, spaceBefore=8, spaceAfter=3)
S_H3 = _style("h3", 10.8, 14, BLUE, FONT_B, spaceBefore=6, spaceAfter=2)
S_BODY = _style("body", 9.9, 14.2, DARK, alignment=TA_JUSTIFY, spaceAfter=4)
S_BODY_L = _style("bodyl", 9.9, 14.2, DARK, alignment=TA_LEFT, spaceAfter=3)
S_SMALL = _style("small", 8.4, 11.4, GREY)
S_TINY = _style("tiny", 7.4, 9.8, GREY)
S_CELL = _style("cell", 8.9, 12.2, DARK, alignment=TA_LEFT)
S_CELL_B = _style("cellb", 8.9, 12.2, DARK, FONT_B, alignment=TA_LEFT)
S_CELL_W = _style("cellw", 8.9, 12.2, WHITE, FONT_B, alignment=TA_LEFT)
S_BOX = _style("box", 9.6, 13.4, DARK, alignment=TA_LEFT)
S_BOX_B = _style("boxb", 9.6, 13.4, NAVY, FONT_B, alignment=TA_LEFT)
S_CAP = _style("cap", 8.0, 10.6, GREY, alignment=TA_LEFT)
S_QUOTE = _style("quote", 10.4, 15, NAVY, FONT_I, alignment=TA_LEFT)


def P(text, style=S_BODY):
    return Paragraph(text, style)


def SP(h=4):
    return Spacer(1, h)


# --------------------------------------------------------------------------- #
# Canvas chart helpers
# --------------------------------------------------------------------------- #
class Chart(Flowable):
    """A fixed-size flowable that delegates drawing to ``fn(canvas, w, h)``."""

    def __init__(self, width, height, fn):
        Flowable.__init__(self)
        self.width = width
        self.height = height
        self.fn = fn

    def wrap(self, aw, ah):
        return (self.width, self.height)

    def draw(self):
        self.fn(self.canv, self.width, self.height)


def _ymap(lo, hi, y0, y1):
    span = (hi - lo) or 1.0
    return lambda p: y0 + (p - lo) / span * (y1 - y0)


def _arrowhead(c, x0, y0, x1, y1, size=6.0):
    c.line(x0, y0, x1, y1)
    ang = math.atan2(y1 - y0, x1 - x0)
    for da in (0.45, -0.45):
        c.line(x1, y1, x1 - size * math.cos(ang - da), y1 - size * math.sin(ang - da))


def render_chart(c, w, h, candles, lo, hi, zones=(), lines=(), marks=(),
                 arrows=(), title="", caption=""):
    pl, pr, pb, pt = 12.0, w - 70.0, 20.0, h - 28.0
    ym = _ymap(lo, hi, pb, pt)
    n = len(candles)
    step = (pr - pl) / n

    def xc(i):
        return pl + step * (i + 0.5)

    def xf(f):
        return pl + f * (pr - pl)

    c.setFillColor(WHITE)
    c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#D9D9D9"))
    c.setLineWidth(0.6)
    c.rect(pl, pb, pr - pl, pt - pb, fill=0, stroke=1)

    # zones
    for (a, b, top, bot, label, col) in zones:
        c.setFillColor(col)
        c.rect(xf(a), ym(bot), xf(b) - xf(a), ym(top) - ym(bot), fill=1, stroke=0)
        c.setFillColor(DARK)
        c.setFont(FONT_B, 6.8)
        c.drawString(xf(a) + 3, ym(top) - 8, label)

    # candles
    bw = max(3.2, step * 0.52)
    for i, (o, hi_, lo_, cl) in enumerate(candles):
        up = cl >= o
        col = GREEN_D if up else RED_D
        c.setStrokeColor(col)
        c.setFillColor(col)
        c.setLineWidth(0.8)
        c.line(xc(i), ym(lo_), xc(i), ym(hi_))
        top, bot = max(o, cl), min(o, cl)
        if top - bot < (hi - lo) * 0.002:
            top += (hi - lo) * 0.004
            bot -= (hi - lo) * 0.004
        c.rect(xc(i) - bw / 2, ym(bot), bw, ym(top) - ym(bot), fill=1, stroke=0)

    # horizontal reference lines
    for (price, label, col, dash) in lines:
        c.setStrokeColor(col)
        c.setLineWidth(1.0)
        c.setDash(dash or [])
        c.line(pl, ym(price), pr, ym(price))
        c.setDash([])
        c.setFillColor(col)
        c.setFont(FONT_B, 6.6)
        c.drawString(pr + 3, ym(price) - 2.2, label)

    # arrows
    for (x0, y0, x1, y1) in arrows:
        c.setStrokeColor(colors.HexColor("#555555"))
        c.setFillColor(colors.HexColor("#555555"))
        c.setLineWidth(0.9)
        _arrowhead(c, xf(x0), ym(y0), xf(x1), ym(y1))

    # numbered marks
    for (i, price, label, col) in marks:
        cx, cy = xc(i), ym(price)
        c.setFillColor(col)
        c.circle(cx, cy, 7, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont(FONT_B, 7.2)
        c.drawCentredString(cx, cy - 2.6, label)

    # title + caption
    c.setFillColor(NAVY)
    c.setFont(FONT_B, 9)
    c.drawString(pl, h - 12, title)
    if caption:
        c.setFillColor(GREY)
        c.setFont(FONT, 6.9)
        c.drawString(pl, 6, caption)


# --------------------------------------------------------------------------- #
# Candle series
# --------------------------------------------------------------------------- #
CHART_W, CHART_H = 493.0, 232.0


def chart_a(c, w, h):
    data = [
        (130.0, 130.6, 129.4, 129.2), (129.2, 129.8, 128.4, 128.6),
        (128.6, 129.0, 127.8, 128.0), (128.0, 128.4, 127.2, 127.4),
        (127.4, 127.8, 126.5, 126.7), (126.7, 127.1, 125.8, 126.0),
        (126.0, 126.4, 125.0, 125.2), (125.2, 125.6, 124.2, 124.4),
        (124.4, 124.8, 123.4, 123.6), (123.6, 124.0, 122.6, 122.8),
        (122.8, 123.4, 121.2, 123.0), (123.0, 124.6, 122.8, 124.4),
        (124.4, 126.0, 124.2, 125.8), (125.8, 127.2, 125.6, 127.0),
        (127.0, 127.8, 126.6, 126.9), (126.9, 127.2, 126.4, 126.6),
        (126.6, 127.4, 126.3, 127.1), (127.1, 128.6, 126.9, 128.4),
        (128.4, 130.0, 128.2, 129.8), (129.8, 131.0, 129.6, 130.8),
    ]
    zones = [(0.30, 0.56, 124.0, 122.4, "POI (demand)", rgba("#9DC3E6", 0.35))]
    lines = [
        (126.4, "entry", BLUE, [3, 2]),
        (120.9, "stop", RED_D, [3, 2]),
        (130.8, "target", GREEN_D, [3, 2]),
    ]
    marks = [(10, 121.3, "1", GOLD), (13, 127.0, "2", GOLD), (16, 126.5, "3", GOLD)]
    render_chart(
        c, w, h, data, 119.4, 131.6, zones=zones, lines=lines, marks=marks,
        title="TRADE A - reversal at demand: sweep, then CHOCH, then retest",
        caption="1 price sweeps below the POI  2 body close breaks the last high (CHOCH)  "
                "3 pullback to the broken level = entry",
    )


def chart_f(c, w, h):
    data = [
        (99.0, 99.6, 98.6, 99.4), (99.4, 100.2, 99.2, 100.0),
        (100.0, 100.8, 99.8, 100.6), (100.6, 101.6, 100.4, 101.4),
        (101.4, 102.4, 101.2, 102.2), (102.2, 103.2, 102.0, 103.0),
        (103.0, 103.8, 102.8, 103.6), (103.6, 104.6, 103.4, 104.4),
        (104.4, 104.8, 103.2, 103.4), (103.4, 106.2, 103.3, 106.0),
        (106.0, 106.4, 105.2, 105.4), (105.4, 105.8, 104.6, 104.9),
        (104.9, 105.2, 104.2, 104.5), (104.5, 105.0, 104.4, 104.8),
        (104.8, 106.0, 104.6, 105.8), (105.8, 107.2, 105.6, 107.0),
        (107.0, 108.4, 106.8, 108.2), (108.2, 109.4, 108.0, 109.2),
        (109.2, 110.0, 109.0, 109.8),
    ]
    zones = [(0.30, 0.50, 104.6, 103.2, "", rgba("#FFD966", 0.45))]
    lines = [
        (104.6, "entry", BLUE, [3, 2]),
        (102.8, "stop", RED_D, [3, 2]),
        (109.6, "target", GREEN_D, [3, 2]),
    ]
    marks = [(8, 104.2, "1", GOLD), (9, 106.2, "2", GOLD), (13, 104.7, "3", GOLD)]
    render_chart(
        c, w, h, data, 98.0, 110.6, zones=zones, lines=lines, marks=marks,
        title="TRADE F - continuation: break (BOS) leaves an order block, first return is entry",
        caption="1 OB = last down candle before the break  2 BOS = body close beyond the prior high  "
                "3 first return to the OB = entry",
    )


def chart_b(c, w, h):
    data = [
        (121.0, 121.4, 120.2, 120.4), (120.4, 120.8, 119.4, 119.6),
        (119.6, 120.0, 118.6, 118.8), (118.8, 119.2, 117.8, 118.0),
        (118.0, 118.6, 116.6, 118.4), (118.4, 120.2, 118.2, 120.0),
        (120.0, 121.2, 119.6, 120.4), (120.4, 122.4, 120.2, 122.2),
        (122.2, 123.0, 121.6, 122.0), (122.0, 124.2, 121.8, 124.0),
        (124.0, 124.8, 122.6, 122.9), (122.9, 123.2, 121.6, 121.8),
        (121.8, 122.4, 121.0, 121.2), (121.2, 122.6, 121.0, 122.4),
        (122.4, 123.8, 122.2, 123.6), (123.6, 125.0, 123.4, 124.8),
    ]
    zones = [
        (0.08, 0.26, 119.0, 117.4, "POI", rgba("#9DC3E6", 0.35)),
        (0.74, 0.92, 121.4, 120.4, "fib band", rgba("#C6E0B4", 0.45)),
    ]
    lines = [
        (121.4, "entry (50%)", BLUE, [3, 2]),
        (117.2, "stop (wave-1 origin)", RED_D, [3, 2]),
        (124.9, "target", GREEN_D, [3, 2]),
    ]
    marks = [(4, 116.8, "1", GOLD), (9, 124.2, "2", GOLD), (12, 121.2, "3", GOLD)]
    render_chart(
        c, w, h, data, 115.9, 125.5, zones=zones, lines=lines, marks=marks,
        title="TRADE B - leading diagonal: 5-wave impulse out of the POI, buy the fib pullback",
        caption="1 sweep  2 five-wave impulse leaves the POI  3 first pullback into the 50-61.8% band = entry",
    )


def chart_c(c, w, h):
    data = [
        (100.0, 100.6, 99.6, 100.4), (100.4, 101.2, 100.2, 101.0),
        (101.0, 101.8, 100.8, 101.6), (101.6, 102.6, 101.4, 102.4),
        (102.4, 103.4, 102.2, 103.2), (103.2, 104.2, 103.0, 104.0),
        (104.0, 104.8, 103.6, 104.4), (104.4, 105.6, 104.2, 105.2),
        (105.2, 106.4, 105.0, 106.0), (106.0, 106.6, 105.2, 105.6),
        (105.6, 106.8, 105.4, 106.4), (106.4, 106.6, 105.0, 105.2),
        (105.2, 105.4, 104.2, 104.4), (104.4, 104.8, 103.4, 103.6),
        (103.6, 104.0, 102.6, 102.8),
    ]
    zones = [(0.56, 0.80, 106.9, 105.1, "POI (supply)", rgba("#F4B6B6", 0.35))]
    lines = [
        (105.1, "entry (reclaim)", BLUE, [3, 2]),
        (107.1, "stop", RED_D, [3, 2]),
        (102.8, "target", GREEN_D, [3, 2]),
    ]
    marks = [(10, 106.9, "1", GOLD), (11, 105.2, "2", GOLD)]
    render_chart(
        c, w, h, data, 99.4, 107.4, zones=zones, lines=lines, marks=marks,
        title="TRADE C - ending diagonal: old trend exhausts into the POI, first reclaim is the trade",
        caption="1 Wave 5 throws above the boundary trendline  2 first close back across the line = entry",
    )


def chart_d(c, w, h):
    data = [
        (109.0, 109.4, 108.2, 108.4), (108.4, 108.8, 107.4, 107.6),
        (107.6, 108.0, 106.6, 106.8), (106.8, 107.2, 105.8, 106.0),
        (106.0, 106.4, 105.0, 105.2), (105.2, 105.6, 104.6, 104.8),
        (104.8, 106.0, 104.4, 105.8), (105.8, 106.2, 105.0, 105.2),
        (105.2, 106.0, 105.0, 105.8), (105.8, 106.8, 105.6, 106.6),
    ]
    zones = [(0.50, 0.80, 106.0, 104.4, "POI", rgba("#9DC3E6", 0.35))]
    lines = [
        (105.3, "entry (50% of body)", BLUE, [3, 2]),
        (104.0, "stop", RED_D, [3, 2]),
        (106.8, "target", GREEN_D, [3, 2]),
    ]
    marks = [(6, 106.0, "1", GOLD), (7, 105.2, "2", GOLD)]
    render_chart(
        c, w, h, data, 103.6, 109.6, zones=zones, lines=lines, marks=marks,
        title="TRADE D - two-bar reversal: bullish engulfing inside the POI (volume must fall)",
        caption="1 engulfing candle inside the POI, with LOWER volume than the bar before it  "
                "2 limit at 50% of the engulfing body",
    )


def chart_e(c, w, h):
    """Two panels: price (top) and RSI (bottom), double top + divergence."""
    data = [
        (100.0, 100.6, 99.6, 100.4), (100.4, 101.4, 100.2, 101.2),
        (101.2, 102.4, 101.0, 102.2), (102.2, 103.4, 102.0, 103.2),
        (103.2, 104.6, 103.0, 104.4), (104.4, 105.2, 104.2, 105.0),
        (105.0, 105.0, 103.8, 104.0), (104.0, 104.2, 103.2, 103.4),
        (103.4, 104.6, 103.2, 104.4), (104.4, 105.0, 104.0, 104.8),
        (104.8, 104.9, 103.6, 103.8), (103.8, 104.0, 103.2, 103.4),
        (103.4, 103.6, 102.6, 102.8), (102.8, 103.0, 102.0, 102.2),
    ]
    pl, pr = 12.0, w - 70.0
    pb, pt = 118.0, h - 28.0
    ym = _ymap(99.4, 105.4, pb, pt)
    n = len(data)
    step = (pr - pl) / n

    def xc(i):
        return pl + step * (i + 0.5)

    def xf(f):
        return pl + f * (pr - pl)

    c.setFillColor(WHITE)
    c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#D9D9D9"))
    c.setLineWidth(0.6)
    c.rect(pl, pb, pr - pl, pt - pb, fill=0, stroke=1)
    c.rect(pl, 40.0, pr - pl, 48.0, fill=0, stroke=1)

    # supply zone covering both peaks
    c.setFillColor(rgba("#F4B6B6", 0.35))
    c.rect(xf(0.58), ym(104.4), xf(0.22), ym(105.4) - ym(104.4), fill=1, stroke=0)
    c.setFillColor(DARK)
    c.setFont(FONT_B, 6.8)
    c.drawRightString(xf(0.80) - 3, ym(105.4) - 8, "POI")

    # candles
    bw = max(3.2, step * 0.52)
    for i, (o, hi_, lo_, cl) in enumerate(data):
        up = cl >= o
        col = GREEN_D if up else RED_D
        c.setStrokeColor(col)
        c.setFillColor(col)
        c.setLineWidth(0.8)
        c.line(xc(i), ym(lo_), xc(i), ym(hi_))
        top, bot = max(o, cl), min(o, cl)
        c.rect(xc(i) - bw / 2, ym(bot), bw, ym(top) - ym(bot), fill=1, stroke=0)

    # neckline + entry/stop/target
    for price, label, col in [
        (103.2, "neckline / entry", BLUE), (105.4, "stop", RED_D), (102.0, "target", GREEN_D),
    ]:
        c.setStrokeColor(col)
        c.setLineWidth(1.0)
        c.setDash(3, 2)
        c.line(pl, ym(price), pr, ym(price))
        c.setDash([])
        c.setFillColor(col)
        c.setFont(FONT_B, 6.6)
        c.drawString(pr + 3, ym(price) - 2.2, label)

    # RSI panel
    ry0, ry1 = 44.0, 88.0
    rym = _ymap(30, 80, ry0, ry1)
    c.setStrokeColor(colors.HexColor("#BFBFBF"))
    c.setLineWidth(0.5)
    for lvl in (30, 50, 70):
        c.setDash(2, 2)
        c.line(pl, rym(lvl), pr, rym(lvl))
        c.setDash([])
        c.setFillColor(GREY)
        c.setFont(FONT, 6)
        c.drawString(pl + 2, rym(lvl) - 6, str(lvl))
    rsi = [52, 55, 58, 62, 66, 72, 64, 58, 63, 66, 60, 54, 48, 44]
    c.setStrokeColor(DARK)
    c.setLineWidth(1.3)
    path = c.beginPath()
    for i, v in enumerate(rsi):
        if i == 0:
            path.moveTo(xc(i), rym(v))
        else:
            path.lineTo(xc(i), rym(v))
    c.drawPath(path)
    # divergence guide
    c.setStrokeColor(colors.HexColor("#BF8F00"))
    c.setLineWidth(1.0)
    c.setDash(2, 2)
    c.line(xc(5), rym(72), xc(9), rym(66))
    c.setDash([])
    c.setFillColor(colors.HexColor("#BF8F00"))
    c.setFont(FONT_B, 6.6)
    c.drawString(xc(9) + 4, rym(66) + 2, "lower high")
    c.setFillColor(GREY)
    c.setFont(FONT, 6.6)
    c.drawString(pl + 2, ry1 + 3, "RSI(14) - price makes a higher high, momentum does not")

    # marks
    for i, price, label in [(5, 105.1, "1"), (9, 104.9, "2"), (12, 102.9, "3")]:
        cx, cy = xc(i), ym(price)
        c.setFillColor(GOLD)
        c.circle(cx, cy, 7, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont(FONT_B, 7.2)
        c.drawCentredString(cx, cy - 2.6, label)

    c.setFillColor(NAVY)
    c.setFont(FONT_B, 9)
    c.drawString(pl, h - 12, "TRADE E - double top at the POI, RSI divergence, neckline break")
    c.setFillColor(GREY)
    c.setFont(FONT, 6.9)
    c.drawString(pl, 6, "1 first peak  2 second peak at the POI within 4.5 pips, RSI lower high  "
                        "3 first body close below the neckline = entry")


def chart_outside(c, w, h):
    data = [
        (100.0, 100.4, 99.6, 100.2), (100.2, 100.8, 100.0, 100.6),
        (100.6, 101.0, 100.4, 100.8), (100.8, 101.2, 100.2, 100.4),
        (100.4, 100.8, 99.8, 100.0), (100.0, 100.4, 99.4, 99.6),
        (99.6, 100.0, 99.0, 99.2), (99.2, 100.6, 99.0, 100.4),
        (100.4, 101.8, 100.2, 101.6), (101.6, 103.0, 101.4, 102.8),
        (102.8, 104.0, 102.6, 103.8), (103.8, 104.4, 103.2, 103.4),
        (103.4, 104.6, 103.2, 104.4), (104.4, 105.6, 104.2, 105.4),
        (105.4, 106.4, 105.2, 106.2),
    ]
    lines = [(101.6, "prior swing high", GREY, [2, 2])]
    render_chart(
        c, w, h, data, 98.8, 107.0, lines=lines,
        title="OUTSIDE THE POI MAP - clean structure with no zone around it",
        caption="A valid-looking break and continuation can print far from any POI. We never measured how often the market respects it.",
    )
    # big question mark in the empty upper-left area
    c.setFillColor(colors.HexColor("#BF8F00"))
    c.setFont(FONT_B, 34)
    c.drawString(84, h - 66, "?")
    c.setFont(FONT_B, 7.4)
    c.setFillColor(colors.HexColor("#7F6000"))
    c.drawString(108, h - 60, "clean structure, no POI")


def draw_backbone(c, w, h):
    c.setFillColor(WHITE)
    c.rect(0, 0, w, h, fill=1, stroke=0)
    boxes = [
        ("1. MAP", "Higher timeframe\nmarks POI zones"),
        ("2. INTERACT", "Price sweeps the\nzone (liquidity)"),
        ("3. CONFIRM", "Lower timeframe\npattern completes"),
        ("4. PLAN", "Limit entry, stop,\ntarget"),
        ("5. RISK / ORDER", "Gates pass, limit\nrests, then fills"),
    ]
    n = len(boxes)
    gap = 10.0
    bw = (w - 16 - gap * (n - 1)) / n
    y0, bh = 44.0, 92.0
    for i, (head, body) in enumerate(boxes):
        x = 8 + i * (bw + gap)
        c.setFillColor(LIGHT)
        c.setStrokeColor(BLUE)
        c.setLineWidth(1.0)
        c.roundRect(x, y0, bw, bh, 7, fill=1, stroke=1)
        c.setFillColor(NAVY)
        c.setFont(FONT_B, 9.2)
        c.drawCentredString(x + bw / 2, y0 + bh - 20, head)
        c.setFillColor(DARK)
        c.setFont(FONT, 7.6)
        for j, line in enumerate(body.split("\n")):
            c.drawCentredString(x + bw / 2, y0 + bh - 40 - j * 12, line)
        if i < n - 1:
            ax = x + bw + 1
            c.setStrokeColor(colors.HexColor("#555555"))
            c.setLineWidth(1.2)
            _arrowhead(c, ax, y0 + bh / 2, ax + gap - 2, y0 + bh / 2, size=5)
    c.setFillColor(GREY)
    c.setFont(FONT, 7.6)
    c.drawString(8, 20, "The same five steps run every trade. Only step 3 (the confirmation pattern) changes between families A, B, C, D, E and F.")


# --------------------------------------------------------------------------- #
# Layout helpers
# --------------------------------------------------------------------------- #
def facts_table(rows, widths=(38 * mm, 136 * mm)):
    data = [[P(label, S_CELL_B), P(value, S_CELL)] for label, value in rows]
    t = Table(data, colWidths=list(widths), hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LGREY),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#D9D9D9")),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E6E6E6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def data_table(header, rows, widths, header_bg=NAVY):
    data = [[P(h, S_CELL_W) for h in header]]
    for row in rows:
        data.append([P(cell, S_CELL) for cell in row])
    t = Table(data, colWidths=widths, hAlign="LEFT", repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LGREY]),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#C9C9C9")),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#DDDDDD")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def sign_box(sign_text, challenge_text, sign2=None, keep=True):
    rows = [[P("YOUR CALL", S_CELL_W)]]
    rows.append([P("[  ]  SIGN - " + sign_text, S_BOX)])
    if sign2:
        rows.append([P("[  ]  SIGN - " + sign2, S_BOX)])
    rows.append([P("[  ]  CHALLENGE (write in your own words, below):", S_BOX)])
    rows.append([P("&nbsp;", S_BOX)])
    rows.append([P("Signature / initials: ______________________     Date: ____________", S_SMALL)])
    t = Table(rows, colWidths=[174 * mm], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), BLUE),
        ("BACKGROUND", (0, 1), (0, -1), AMBER),
        ("BOX", (0, 0), (-1, -1), 0.9, GOLD),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return KeepTogether([t]) if keep else t


def callout(title, body, bg=LIGHT, border=BLUE):
    t = Table([[P("<b>" + title + "</b>", S_BOX_B)], [P(body, S_BOX)]],
              colWidths=[174 * mm], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.8, border),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def bullets(items):
    return [P("&#8226;&nbsp;&nbsp;" + it, S_BODY_L) for it in items]


def h1(text):
    return [P(text, S_H1)]


def h2(text):
    return [P(text, S_H2)]


# --------------------------------------------------------------------------- #
# Sections
# --------------------------------------------------------------------------- #
def cover():
    out = [SP(60)]
    out.append(P("SMC Design Lock", S_TITLE))
    out.append(P("Expert Review Pack", S_TITLE))
    out.append(SP(8))
    out.append(P("Reading the machine's trade stories - then signing or challenging each one", S_SUB))
    out.append(SP(18))
    rule = Table([[""]], colWidths=[174 * mm], rowHeights=[2])
    rule.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BLUE)]))
    out.append(rule)
    out.append(SP(18))
    out.append(P(
        "This pack is written for a discretionary trader, not for a programmer. "
        "It explains, in plain language and with simple chart sketches, what the "
        "system we built actually does - the complete story of the two live trade "
        "families (A and F) from start to finish - and then sets out the remaining "
        "families (B, C, D, E) for your judgement.", S_BODY))
    out.append(SP(6))
    out.append(P(
        "For each family you only need to do two things: read the story, follow the "
        "chart steps, then either SIGN the design lock or CHALLENGE it in your own "
        "words. Your words, not our labels, are what the next design cycle will follow.",
        S_BODY))
    out.append(SP(30))
    out.append(facts_table([
        ("Prepared for", "The trading expert (design authority)"),
        ("Prepared by", "Research engineering"),
        ("Version", "1.0 - December 2026"),
        ("Scope", "A and F end-to-end; B, C, D, E and the outside-POI gap as a sign-off checklist"),
        ("Important", "No profit, expectancy or edge claim is made anywhere in this pack. "
                      "It is about whether the machine implements the trade idea you mean."),
    ]))
    out.append(SP(20))
    out.append(P(
        "\"We built a working machine. Several named ideas barely appear under our written "
        "rules. We need you to confirm each story with a chart recipe - and to tell us "
        "whether we must also study structure outside our POI map. Without that, more "
        "coding will not create real expectancy.\"", S_QUOTE))
    out.append(PageBreak())
    return out


def how_to_use():
    out = h1("How to use this pack")
    out.append(P(
        "Every family follows the same five-part layout, so you always know where you are:",
        S_BODY))
    out.append(SP(2))
    out.append(data_table(
        ["Part", "What it contains", "What you do"],
        [
            ["1. Story", "The trade idea in one sentence and a short numbered sequence.", "Read it. Does it match how you trade?"],
            ["2. Chart sketch", "A simplified candle picture with the key points numbered.", "Follow 1-2-3 on the drawing."],
            ["3. What we built", "The exact rules the machine applies, in plain words.", "Look for anything that is not your idea."],
            ["4. What we saw", "Honest counts from our frozen 6-month test window.", "Judge whether 'rare' is expected or wrong."],
            ["5. Sign / Challenge", "A tick box to accept, or space to rewrite the idea.", "Sign, or write your version."],
        ],
        [34 * mm, 82 * mm, 58 * mm],
    ))
    out.append(SP(10))
    out.append(P("The vocabulary we use", S_H2))
    out.append(P(
        "These are the words we use in the rest of the pack. They are our shorthand; if your "
        "meaning is different, that difference is exactly what we need to hear.", S_BODY))
    out.append(SP(2))
    out.append(data_table(
        ["Word", "What we mean by it"],
        [
            ["POI", "Point of Interest - a zone where the market may react: supply, demand, an order block, an imbalance (FVG). It is a map of where we are allowed to care, not the whole market."],
            ["Sweep", "Price runs through a obvious high/low (taking liquidity) and comes back. We treat the sweep as part of the story, not as the entry."],
            ["BOS", "Break of Structure - a body close beyond the prior swing in the direction of the trend. It says the trend continues."],
            ["CHOCH", "Change of Character - a body close beyond the last swing against the prior move. It is the first sign the direction may have changed."],
            ["OB", "Order Block - the last opposing candle before the impulse that broke structure. We use its full wick range as a zone."],
            ["FVG", "Fair Value Gap - an imbalance left by a fast move; price often returns to fill it."],
            ["LTF / HTF", "Lower / Higher timeframe. The higher timeframe draws the map; the lower timeframe gives the entry."],
            ["C3", "Our name for one hard rule: the bar that confirms the setup must close INSIDE the POI body. Outside means no trade."],
        ],
        [24 * mm, 150 * mm],
    ))
    out.append(SP(10))
    out.append(callout(
        "The one thing to remember",
        "We are not asking 'is SMC real?'. We are asking a narrower, answerable question: "
        "<b>does the machine implement the trade you actually take?</b> If the rules are right "
        "and the market is simply quiet, that is useful. If the rules are wrong, no amount of "
        "extra coding will produce a real edge.",
        bg=AMBER, border=GOLD))
    out.append(PageBreak())
    return out


def backbone():
    out = h1("Part 1 - The shared backbone")
    out.append(P(
        "Every family runs through the same five-step machine. The only step that changes "
        "between families is step 3, the confirmation pattern. That is why we can teach you "
        "two complete stories and then treat the rest as variations.", S_BODY))
    out.append(SP(4))
    out.append(Chart(493, 160, draw_backbone))
    out.append(SP(6))
    out.append(P(
        "In plain words: the higher timeframe says <b>where</b> we may trade. Price must then "
        "interact with that zone (usually a sweep). Only after that may a lower-timeframe "
        "pattern complete. The pattern produces a plan: a limit entry, a stop and a target. "
        "Risk checks run last. If any check fails, the trade is refused - and we record why.",
        S_BODY))
    out.append(SP(4))
    out.append(callout(
        "Two rules that apply to every family",
        "1. <b>One story, one trade.</b> If two zones describe the same plan at the same time, "
        "only one order is allowed. The other is dropped, not counted as a lost trade.<br/>"
        "2. <b>One-shot episode.</b> A zone that has been swept gets one confirmation window. "
        "When that window is used or expires, the zone is done. This is why a family can look "
        "'starved' even when the market is busy: another family may have used the window first.",
        bg=LIGHT, border=BLUE))
    out.append(SP(8))
    out.append(P(
        "The two clocks we keep separate", S_H3))
    out.append(P(
        "The <b>episode window</b> (20 higher-timeframe bars after the sweep) decides whether a zone "
        "is still live. Each family also has its own <b>pattern expiry</b> (for example 15 bars for E). "
        "A setup must satisfy both. We never merge the two clocks to make a trade fit.", S_BODY))
    out.append(PageBreak())
    return out


def trade_a():
    out = h1("Part 2 - Trade A: the CHOCH reversal, end to end")
    out.append(P("Status: built, measured, and the cleanest illustration of the full pipeline.", S_SMALL))
    out.append(SP(4))
    out.append(P("The story in one sentence", S_H2))
    out.append(P(
        "Price reaches a validated POI, the POI is <b>swept</b>, a lower timeframe makes a "
        "<b>CHOCH</b> (a body close back in the POI's direction), and we trade the <b>retest of "
        "the broken level</b>, with the stop beyond the sweep extreme.", S_BODY))
    out.append(SP(2))
    out.append(Chart(CHART_W, CHART_H, chart_a))
    out.append(SP(4))
    out.append(P("What the machine does, step by step", S_H2))
    out.append(data_table(
        ["Step", "What the machine checks", "Why it matters"],
        [
            ["1. Map", "A POI is detected on a higher timeframe and 'armed' at a known instant.", "The zone must exist before price interacts with it."],
            ["2. Interaction", "Price must sweep the POI after it was armed.", "An untouched zone is not a setup; the sweep is the liquidity event."],
            ["3. Window", "The sweep opens a one-shot window of 20 higher-timeframe bars.", "The confirmation must happen while the story is fresh."],
            ["4. Confirmation", "On the lower timeframe, a body close breaks the last swing in the POI's direction. Only Rule 1 and Rule 2 (body close) are live; wick-only is research-only.", "This is the CHOCH - the first evidence that price is turning at the zone."],
            ["5. C3", "The confirmation bar must CLOSE inside the POI body. Outside = rejected.", "A turn that happens away from the zone did not confirm at the zone."],
            ["6. Plan", "Entry = limit at the broken level. Stop = sweep extreme plus a 0.3 x ATR buffer. Target = first structural swing, or a frozen 4 x ATR fallback.", "The plan is owned by the structure, not by a fixed number of pips."],
            ["7. One story", "An identical plan already live? Drop the duplicate and retire the zone.", "Prevents the same idea being counted several times."],
            ["8. Risk", "Session, news, breaker, same-level, sweep and spread gates, in that order.", "First block wins; the reason is recorded."],
            ["9. Place / fill", "A resting LIMIT. It fills only if price touches it; otherwise it expires.", "No chase, no market order."],
        ],
        [22 * mm, 84 * mm, 68 * mm],
    ))
    out.append(KeepTogether([
        P("What we finished and what we saw", S_H2),
        facts_table([
        ("Test window", "Frozen 6 months: June to November 2025, on 5-minute execution bars, with A as the only family in the book."),
        ("Armed POIs", "286 zones were armed across the higher timeframes."),
        ("Completions", "120 CHOCH completions on 66 distinct zones."),
        ("C3 rejects", "73 completions closed outside the POI body and were correctly refused."),
        ("Routes", "47 plans won their window and entered the risk path."),
        ("One-story", "18 duplicate plans were dropped; in every case the twin placed an order."),
        ("Submitted", "29 plans reached the risk seam."),
        ("Session blocks", "6 were blocked in the 20:00-24:00 UTC gap and, on the backtest path, never retried."),
        ("Placed / filled", "23 placed, 21 filled, 2 never touched."),
        ("Honest limit", "This is an A-only book. With no other family competing, A wins windows it would lose in the real mixed book. It is an upper bound, not A's product contribution."),
        ]),
    ]))
    out.append(SP(6))
    out.append(P("Where it struggles", S_H2))
    out.append(P(
        "In the mixed book (all families competing), A is thin: on the recorded 3-month run it "
        "had 3 routes, 0 placements and 2 session blocks. The A-only 6-month numbers above are "
        "what A does when it owns every window. The difference is competition, not a broken "
        "trigger. Separately, 6 of 47 routes (12.8%) were blocked by the session gap and never "
        "given a second chance - we record that as a composition gap, not as proof that A is rare.",
        S_BODY))
    out.append(SP(4))
    out.append(P("Your checklist for A", S_H3))
    out.append(P("1. Is the POI the reason price turns, and is the sweep genuinely part of the story?   "
                 "2. Must the CHOCH be a body close on the lower timeframe?   "
                 "3. Must the confirming bar close inside the zone (our C3 rule)?   "
                 "4. Is the retest of the broken level the right entry, or do you enter on the break?   "
                 "5. Is the stop beyond the sweep extreme correct?   "
                 "6. Is the first structural swing the right target?", S_BODY))
    out.append(SP(3))
    out.append(sign_box(
        "A as described is the correct reversal story; keep it as one family.",
        "Rewrite A in your words: entry, stop, target, and what must be true before it is valid."))
    out.append(PageBreak())
    return out


def trade_f():
    out = h1("Part 3 - Trade F: the continuation (BOS + OB), end to end")
    out.append(P("Status: built, live, and the most active family in our tests.", S_SMALL))
    out.append(SP(4))
    out.append(P("The story in one sentence", S_H2))
    out.append(P(
        "A trend is already established. Price makes a <b>BOS</b> (a body close beyond the prior "
        "swing in the trend direction), leaving an <b>order block</b> at the origin of that move. "
        "Price returns to the order block for the <b>first time</b>, and we enter with the "
        "continuation - not a reversal.", S_BODY))
    out.append(SP(2))
    out.append(Chart(CHART_W, CHART_H, chart_f))
    out.append(SP(4))
    out.append(P("What the machine does, step by step", S_H2))
    out.append(data_table(
        ["Step", "What the machine checks", "Why it matters"],
        [
            ["1. Map", "A POI is detected on a higher timeframe and armed, exactly as for A.", "F still trades only from a zone - it is not a free-standing breakout system."],
            ["2. Interaction", "Price sweeps the POI after it was armed, opening the one-shot window.", "Same story gate as every other family."],
            ["3. BOS", "On the lower timeframe, the first body close beyond the prior swing in the POI's direction.", "This is the continuation break. F fires on the FIRST such break, not a later one."],
            ["4. Order block", "The nearest candle BEFORE the BOS candle whose body opposes the trend. Its full wick range is the OB zone.", "This is the V1 definition: the last opposing candle before the impulse."],
            ["5. First touch", "The first bar after the BOS whose range reaches the OB's near edge. It must be THIS bar.", "F is a first-touch signal; it cannot be re-armed or chased."],
            ["6. Entry", "The resting limit is anchored to the routed POI zone at the near edge. If the OB sits outside the zone, the entry re-anchors to the nearest zone edge.", "Keeps the trade on the zone that justified it, instead of off-zone."],
            ["7. Stop", "Beyond the OB's far edge with the same 0.3 x ATR buffer. For a re-anchored entry, beyond the zone's far edge.", "The stop always stays on the protective side of the entry."],
            ["8. C3", "The completion bar must close inside the POI body, exactly as for A.", "One validity rule for every family."],
            ["9. Plan / risk / fill", "Target = first structural swing or 4 x ATR fallback; then the same one-story, risk and limit mechanics.", "F is not a shortcut around the pipeline."],
        ],
        [22 * mm, 84 * mm, 68 * mm],
    ))
    out.append(SP(6))
    out.append(P("What we finished and what we saw", S_H2))
    out.append(facts_table([
        ("Test window", "One-year post-R1 book: November 2024 to October 2025, all families, 592 fills reviewed."),
        ("Activity", "F produced 351 of those fills - by far the most active family."),
        ("Structure check", "100% of F fills had a POI, an interaction before the confirmation, the locked lower timeframe, and an in-zone limit."),
        ("Target check", "Only 63.2% carried a structural target; 36.8% used the 4 x ATR fallback. This is F's largest representational gap."),
        ("Entry location", "93.4% were not at the zone's chase edge; F fills essentially at the confirmation price (median -0.03 ATR)."),
        ("Stop", "70.1% of F stops sit inside the POI zone, which is allowed by our ATR-buffer rule but worth your eye."),
        ("Honest limit", "These are engineering counts. No spread cost, no profit and no expectancy claim. 'Most fills' is not 'best idea'."),
    ]))
    out.append(SP(6))
    out.append(P("Where it struggles", S_H2))
    out.append(P(
        "The machine loves this story. That is the risk: left alone, the product becomes "
        "'F-only' while the other ideas starve. You have already forbidden F-only as the "
        "finished product, so F must stay one family among several. The second weakness is "
        "the target: more than a third of F plans have no structural swing in front of them "
        "and fall back to a fixed 4 x ATR target. If you require a structural target, that is "
        "a design ruling we should record.", S_BODY))
    out.append(SP(4))
    out.append(P("Your checklist for F", S_H3))
    out.append(P("1. Is a continuation break allowed to be a trade on its own, or must it always sit "
                 "inside a higher-timeframe POI?   "
                 "2. Is the order block the last opposing candle before the break, with its full wick range?   "
                 "3. Is the FIRST return to the order block the entry, or do you wait for a second test?   "
                 "4. Must the confirming bar close inside the zone (C3)?   "
                 "5. Is the stop beyond the order block's far edge correct, or do you use the zone's far edge?   "
                 "6. Is the first structural swing the target, and is the 4 x ATR fallback acceptable when none exists?", S_BODY))
    out.append(SP(3))
    out.append(sign_box(
        "F as described is correct; keep it as ONE family, never the whole product.",
        "Rewrite F in your words: entry, stop, target, and whether it must always sit inside a POI.",
        sign2="F may trade as a continuation without a POI only if: ______________________________"))
    out.append(PageBreak())
    return out


def poi_anchor():
    out = h1("Part 4 - The POI anchor, and the gap we left")
    out.append(P(
        "You told us before: a POI is an area where the market may react. That is how we "
        "narrowed the research. But narrowing is not the same as proving. We need to be honest "
        "about what that choice bought and what it cost.", S_BODY))
    out.append(SP(4))
    out.append(data_table(
        ["Topic", "What we did", "What it means"],
        [
            ["POI = reaction map", "Every family must trade from, or be tied to, a POI zone. No family may invent a zone because a pattern looks nice.", "This is the map, not the whole market."],
            ["Outside-POI structure", "We did NOT systematically study clean BOS / CHOCH / OB / FVG structure that forms away from our POI list.", "This is our negligence. We cannot say POI is necessary, because we never measured what happens without it."],
            ["Why it matters", "If the market respects good structure outside a POI often, our research under-estimates opportunity and over-states the need for a POI.", "If it does not, POI-only is justified - but we should be able to say so with numbers."],
        ],
        [40 * mm, 76 * mm, 58 * mm],
    ))
    out.append(SP(6))
    out.append(Chart(CHART_W, 210, chart_outside))
    out.append(SP(6))
    out.append(P("What we need from you", S_H2))
    out.append(P(
        "One sentence, in your own words: when a clean structure appears far from any POI, "
        "should the machine ever arm - and if so, what makes that structure good enough? "
        "Or is POI-only the correct discipline for V1?", S_BODY))
    out.append(SP(3))
    out.append(sign_box(
        "POI is the map: we hunt reactions and confirmations in, or tightly tied to, these zones.",
        "Outside-POI: study it next (describe what 'structure' means to you) / ignore it for V1."))
    return out


def family_header(letter, name, status, color=BLUE):
    t = Table([[P("<b>FAMILY " + letter + "</b>", ParagraphStyle(
        "fh", fontName=FONT_B, fontSize=16, leading=19, textColor=WHITE)),
        P(status, ParagraphStyle("fs", fontName=FONT_B, fontSize=8.4, leading=10.5,
                                 textColor=NAVY, alignment=TA_LEFT))]],
        colWidths=[42 * mm, 132 * mm], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), color),
        ("BACKGROUND", (1, 0), (1, 0), AMBER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("BOX", (0, 0), (-1, -1), 0.6, color),
    ]))
    namep = P("<b>" + name + "</b>", S_H2)
    return [t, SP(3), namep]


def family_b():
    out = [SP(8)]
    out += h1("Part 5 - The remaining families: sign or challenge")
    out.append(P(
        "Each family below is short on purpose. Read the story, follow the numbers on the chart, "
        "then choose SIGN or CHALLENGE. If the chart drawing is not exactly your pattern, say so - "
        "that is the most useful answer you can give us.", S_BODY))
    out.append(SP(8))
    out.append(PageBreak())
    out += family_header("B", "Leading diagonal (five-wave impulse out of the POI)",
                         "STATUS: signal-only in the mixed book; 1 fill when it owns the window", BLUE)
    out.append(SP(6))
    out.append(P("Our understanding", S_H3))
    out.append(P(
        "Price sweeps a validated POI, then a five-wave impulse forms OUT OF that POI. The first "
        "pullback into the 50%-61.8% Fibonacci retracement of that impulse is the entry, with the "
        "stop beyond the Wave-1 origin.", S_BODY))
    out.append(SP(2))
    out.append(Chart(CHART_W, 208, chart_b))
    out.append(SP(4))
    out.append(facts_table([
        ("What we built", "A deterministic five-swing chain in the POI's direction; entry at the 50% level; stop at the Wave-1 origin; first close into the 50-61.8% band is the completion."),
        ("What we saw", "6-month B-only book: 16 completions, 13 rejected by C3, 3 routes, 1 placement, 1 fill. In the mixed book: 5 completions, all C3-rejected, 0 routes."),
        ("Why it struggles", "B's entry is owned by the impulse, but our validity rule (C3) requires the confirmation close to sit inside the POI body. When the impulse travels away from the zone, the fib band is away from the zone too, so C3 rejects it."),
        ("The honest catch", "In the mixed book the one POI class where B's close did land inside the body had already been used by F. So B looks starved mostly because another family won its window - not because the pattern never works."),
        ("Open question", "Is B's trade the fib retracement (impulse-owned) or a retracement of the POI itself (zone-owned)? These are different strategies."),
    ]))
    out.append(SP(4))
    out.append(P("Your checklist for B", S_H3))
    out.append(P("1. Does the five-wave impulse have to start AT the POI?   "
                 "2. Is the 50%-61.8% band the entry, or do you enter at the POI edge?   "
                 "3. Is the stop beyond the Wave-1 origin?   "
                 "4. Is B rare for you, or should it appear more often than our rules allow?", S_BODY))
    out.append(SP(3))
    out.append(sign_box(
        "B is rare and the low count is acceptable; keep it as written.",
        "B is a zone retracement, not a fib retracement - here is my version: ______________",
        sign2="Drop B from V1."))
    out.append(PageBreak())
    return out


def family_c():
    out = family_header("C", "Ending diagonal (exhaustion into the POI, first reclaim)",
                        "STATUS: reachable after a clock fix; 1 fill when it owns the window", BLUE)
    out.append(SP(6))
    out.append(P("Our understanding", S_H3))
    out.append(P(
        "A trend ends at a validated POI. A contracting five-wave diagonal travels INTO the POI "
        "with the old trend. Wave 5 throws beyond the boundary trendline, and the first close back "
        "across that line is the trade. Stop beyond the Wave-5 extreme.", S_BODY))
    out.append(SP(2))
    out.append(Chart(CHART_W, 208, chart_c))
    out.append(SP(4))
    out.append(facts_table([
        ("What we built", "A five-swing contracting diagonal against the trade direction; Wave 5 must pierce the boundary; the first close back across it is the completion. Entry at the boundary, stop beyond Wave 5."),
        ("The clock fix", "Originally C could never fire: it expired 3 bars after the Wave-5 candle, but our swing detector cannot see that candle until 5 bars later. We moved the clock to start when the pattern becomes knowable, and kept the frozen 3-bar life. C then became reachable."),
        ("What we saw", "6-month C-only book: 2 completions, 1 C3 reject, 1 route, 1 placement, 1 fill. In the mixed book: 1 completion, 0 routes - the only C3-valid POI had already been used by F."),
        ("Why it struggles", "Same allocation problem as B: C's one good POI in the mixed book was an episode F won 145 bars before C's pattern existed. C-only proves the pattern can trade; the mixed book shows it rarely gets the window."),
    ]))
    out.append(SP(4))
    out.append(P("Your checklist for C", S_H3))
    out.append(P("1. Is the ending diagonal a contracting five-wave move INTO the POI?   "
                 "2. Is the Wave-5 throw through the boundary trendline required?   "
                 "3. Is the first close back across the line the entry, with the stop beyond Wave 5?   "
                 "4. Is C rare enough that one trade in six months is plausible, or is our pattern too strict?", S_BODY))
    out.append(SP(3))
    out.append(sign_box(
        "C is rare and the low count is acceptable; keep it as written.",
        "Rewrite C in your words (what makes the diagonal, where is entry and stop): __________",
        sign2="Drop C from V1."))
    out.append(PageBreak())
    return out


def family_d():
    out = family_header("D", "Two-bar reversal (engulfing with a volume condition)",
                        "STATUS: blocked - our historical feed has no usable volume", RED_D)
    out.append(SP(6))
    out.append(P("Our understanding", S_H3))
    out.append(P(
        "Price reaches a validated POI. A two-candle engulfing reversal forms inside the zone. "
        "The frozen rule adds one condition: the engulfing candle's volume must be LOWER than the "
        "candle before it. Entry is a limit at 50% of the engulfing body; stop beyond the "
        "two-bar extreme.", S_BODY))
    out.append(SP(2))
    out.append(Chart(CHART_W, 208, chart_d))
    out.append(SP(4))
    out.append(facts_table([
        ("What we built", "The engulfing detector, the in-zone test, the 50%-of-body limit and the pattern-extreme stop are all coded."),
        ("What we saw", "Nothing measurable. The frozen volume condition cannot be evaluated: our historical feed's volume field is empty/zero. This is a data block, not a market verdict."),
        ("Why it struggles", "We refuse to invent volume or substitute a proxy, because that would change the rule you gave us. D is parked until real volume exists - or until you define D without it."),
    ]))
    out.append(SP(4))
    out.append(P("Your checklist for D", S_H3))
    out.append(P("1. Is the engulfing candle inside the POI, with lower volume than the prior bar, your rule?   "
                 "2. If we have no volume, should we park D, or can you define it without volume?   "
                 "3. Is the entry at 50% of the engulfing body, with the stop beyond the pattern extreme?", S_BODY))
    out.append(SP(3))
    out.append(sign_box(
        "Park D until real volume data exists.",
        "Define D WITHOUT volume (write the rule): ______________________________________",
        sign2="Delete D from V1."))
    out.append(PageBreak())
    return out


def family_e():
    out = family_header("E", "Double top / bottom + RSI divergence, as CONFIRMATION",
                        "STATUS: research-only hybrid; zero completions in 6 months", BLUE)
    out.append(SP(6))
    out.append(P("Our understanding", S_H3))
    out.append(P(
        "The POI owns the trade. After the POI is swept, price prints a double top (or bottom) "
        "whose second peak sits at the zone. RSI makes a lower high (higher low) than at the first "
        "peak. The first body close through the neckline is the entry, with the stop beyond the "
        "second peak. E is never a standalone divergence scan.", S_BODY))
    out.append(SP(2))
    out.append(Chart(CHART_W, 205, chart_e))
    out.append(SP(4))
    out.append(facts_table([
        ("What we built", "POI-first sequencing: POI armed, sweep opens the episode, and only then may E evaluate. The two peaks must be 'equal' within the frozen 4.5-pip tolerance; the second peak must sit within 0.5 x ATR of the zone; RSI(14) must diverge; the first neckline break is the completion."),
        ("What we saw", "Frozen 6 months: 14,161 E evaluations, 0 completions, 0 routes, 0 fills. In a wider counterfactual that ignores the POI-first anchor, the geometry can be seen 352 times at the equality filter and 3 times at the end - but the anchored book sees none."),
        ("Why it struggles", "Two frozen rules collide. First, two H1 swing highs must be within 4.5 pips - very rare. Second, the neckline must break at a bar where the second peak is already knowable; in the one qualifying case the break came 2 bars too early. Zero can mean 'correctly strict' or 'stricter than how you trade divergence'."),
        ("The honest question", "May E fire when there is divergence but no POI? May it fire when the POI exists but no sweep? Your answer decides whether our zero is correct or a definition error."),
    ]))
    out.append(SP(4))
    out.append(KeepTogether([
        P("Your checklist for E", S_H3),
        P("1. Is E only a confirmation after a POI (and a sweep), never a standalone scan?   "
          "2. Do the two peaks have to be 'equal' within about 4.5 pips, or is a wider double top still valid?   "
          "3. Must the second peak sit at the zone?   "
          "4. Is the first neckline break the entry, with the stop beyond the second peak?   "
          "5. Is zero trades in a quiet six months acceptable, or does that tell you the rule is too strict?", S_BODY),
        SP(3),
        sign_box(
            "E is only after POI (+ sweep if you require it); zero on a quiet window is acceptable.",
            "When E is allowed, in your words (including whether POI and sweep are required): ______",
            sign2="E may fire without a POI (freer divergence trading) - here is my rule: ____________",
            keep=False),
    ]))
    out.append(PageBreak())
    return out


def sign_sheet():
    out = h1("Part 6 - One-page sign sheet")
    out.append(P(
        "Use this page as the summary. Tick SIGN where our design matches your trading; tick "
        "CHALLENGE and write the correction where it does not. Nothing here is binding until "
        "you sign it.", S_BODY))
    out.append(SP(6))
    rows = [
        ["POI = reaction map; main hunt zone", "[  ] SIGN", ""],
        ["Outside-POI research", "[  ] do   [  ] don't", ""],
        ["Default sequence: sweep -> structure -> LTF entry", "[  ] SIGN", ""],
        ["A: CHOCH reversal as described", "[  ] SIGN", ""],
        ["F: continuation as described, ONE family only", "[  ] SIGN", ""],
        ["B: keep rare   /   drop   /   rewrite", "[  ] keep   [  ] drop", ""],
        ["C: keep rare   /   drop   /   rewrite", "[  ] keep   [  ] drop", ""],
        ["D: park   /   no-volume rule   /   drop", "[  ] park   [  ] drop", ""],
        ["E: only with POI (hybrid)   /   freer E", "[  ] hybrid   [  ] freer", ""],
        ["Minimum trades before we may talk about 'expectancy'", "[  ] number: ______", ""],
    ]
    t = Table([[P("Topic", S_CELL_W), P("Your tick", S_CELL_W), P("Challenge / note", S_CELL_W)]] +
              [[P(a, S_CELL), P(b, S_CELL), P(c, S_CELL)] for a, b, c in rows],
              colWidths=[78 * mm, 46 * mm, 50 * mm], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LGREY]),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#C9C9C9")),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#DDDDDD")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    out.append(t)
    out.append(SP(10))
    out.append(P("In your own words", S_H2))
    out.append(P("I agree the machine should implement: ________________________________________________", S_BODY))
    out.append(SP(10))
    out.append(P("I forbid the machine from: __________________________________________________________", S_BODY))
    out.append(SP(10))
    out.append(P("The one rule I most want changed: ___________________________________________________", S_BODY))
    out.append(SP(14))
    out.append(P("Expert name: __________________________     Signature / initials: __________________", S_BODY))
    out.append(P("Date: ____________________", S_BODY))
    out.append(SP(10))
    out.append(callout(
        "What happens after you sign",
        "We redesign only the rows you challenge. We do not run a blanket rewrite from public "
        "web definitions, and we do not loosen thresholds to force trades. Only after the signed "
        "families exist in a sample size you accept may anyone use the word 'expectancy'.",
        bg=GREEN, border=GREEN_D))
    out.append(PageBreak())
    return out


def progress():
    out = h1("Part 7 - Progress so far (honest, short)")
    out.append(P(
        "This table is the one-page truth of the programme. It is here so the expert can see "
        "what is finished before being asked to judge the rest.", S_BODY))
    out.append(SP(4))
    out.append(data_table(
        ["Piece", "Done?", "Plain-language result", "Struggle"],
        [
            ["Engine / multi-timeframe plumbing", "Yes", "The bot scans the higher timeframe, refines lower, places and manages orders on the demo path.", "Complexity; must stay honest."],
            ["Timing clock (O3)", "Yes", "Fixed a bug where timing stamps lied about when a setup was live.", "Engineering, not SMC theory."],
            ["Stop-already-passed guard (R7)", "Yes", "Refuses a limit when price has already run through the stop.", "Engineering."],
            ["F - continuation (BOS + OB)", "Yes", "Most activity in our tests: 351 fills in the one-year book; 100% on-story structure.", "Easy to over-trust; forbidden as the only product. Target gap (36.8% fallback)."],
            ["A - CHOCH reversal", "Yes", "6-month A-only: 47 routes, 23 placed, 21 fills.", "Upper bound on A; thin in the mixed book; 12.8% session-gap block."],
            ["B - leading diagonal", "Built", "6-month B-only: 16 completions, 3 routes, 1 fill. Mixed book: 0 routes.", "Rare vs wrong lock vs window; C3 vs impulse-owned entry."],
            ["C - ending diagonal", "Built (reachable after clock fix)", "6-month C-only: 2 completions, 1 fill. Mixed book: 0 routes.", "F wins its only C3-valid POI."],
            ["D - two-bar reversal", "Blocked", "Cannot evaluate the frozen volume condition; the feed has no volume.", "Data, not market verdict."],
            ["E - divergence as confirmation", "Research", "6-month hybrid: 0 completions / 0 routes / 0 fills in 14,161 evaluations.", "Correct rarity or stricter than the expert's idea."],
            ["Outside-POI structure", "Not done", "We never measured clean structure away from a POI.", "Our negligence; needs an expert order."],
            ["Expectancy / live edge", "Not done", "No sample of true trades means no expectancy claim.", "Sample and idea fidelity first."],
        ],
        [38 * mm, 26 * mm, 60 * mm, 50 * mm],
    ))
    out.append(SP(8))
    out.append(callout(
        "Programme rule, stated for the expert",
        "We are not shipping 'F/A only' as the finished multi-idea product. We need the full set "
        "of ideas you care about, written so a machine cannot twist them. A zero under a written "
        "rule is useful evidence; a zero under a rule you never meant is just a wrong test.",
        bg=AMBER, border=GOLD))
    out.append(SP(10))
    out.append(P(
        "End of pack. If a drawing does not match your chart, mark it and say so - a corrected "
        "sketch from you is worth more than another public-web rewrite.", S_SMALL))
    return out


# --------------------------------------------------------------------------- #
# Build
# --------------------------------------------------------------------------- #
def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 7.3)
    canvas.setFillColor(GREY)
    canvas.drawString(18 * mm, 10 * mm, "SMC Design Lock - Expert Review Pack")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, "Page %d" % doc.page)
    canvas.setStrokeColor(colors.HexColor("#CCCCCC"))
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
    canvas.restoreState()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(os.path.dirname(here))
    out_path = os.path.join(root, "06_RESEARCH", "EXPERT_DESIGN_LOCK_PACK.pdf")

    doc = SimpleDocTemplate(
        out_path, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=16 * mm, bottomMargin=16 * mm,
        title="SMC Design Lock - Expert Review Pack",
        author="SMC research engineering",
        subject="A and F end-to-end; B/C/D/E sign-off checklist",
    )

    story = []
    story += cover()
    story += how_to_use()
    story += backbone()
    story += trade_a()
    story += trade_f()
    story += poi_anchor()
    # family_b introduces Part 5, so emit its heading before the page break it already has
    story += family_b()
    story += family_c()
    story += family_d()
    story += family_e()
    story += sign_sheet()
    story += progress()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print("WROTE", out_path)


if __name__ == "__main__":
    main()
