"""Build docs/EVS_Project_Report.pdf from docs/report.md and the charts in analysis/output/.

Usage:
    pip install "reportlab<4.3"        (any 4.x works on Python 3.10+)
    python3 docs/build_pdf.py

Re-run it whenever report.md or the charts change. The markdown subset used in
report.md is supported: headings, paragraphs, bullet and numbered lists, tables,
**bold**, *italic* and `code`. The ASCII architecture diagram is replaced by a
drawn diagram, and "(Chart: `analysis/output/x.png`.)" references become figures.
"""

import math
import os
import re
import sys

try:
    from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether,
                                    ListFlowable, ListItem, NextPageTemplate, PageBreak, PageTemplate,
                                    Paragraph, Preformatted, Spacer, Table, TableStyle)
    from reportlab.platypus.tableofcontents import TableOfContents
except ImportError:
    sys.exit('reportlab is missing: pip install "reportlab<4.3"')

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "report.md")
OUT = os.path.join(HERE, "EVS_Project_Report.pdf")
CHARTS = os.path.join(ROOT, "analysis", "output")

NAVY = colors.HexColor("#1b3d6d")
INK = colors.HexColor("#17212e")
MUTED = colors.HexColor("#5d6b7a")
LINE = colors.HexColor("#d5dce5")
TINT = colors.HexColor("#eef3f9")
ZEBRA = colors.HexColor("#f6f8fb")

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm
BODY_W = PAGE_W - 2 * MARGIN

FIG_CAPTIONS = {
    "comparison_chart.png": "Illustrative soil pH and NPK levels across crop sites (values from the Review 1 slides).",
    "block_ratings.png": "Share of Soil Health Card samples in each rating, by block (Bengaluru Urban and Rural, cycle 2026-27).",
    "year_stability.png": "Share of the least favourable rating in each block, 2025-26 against 2026-27.",
}
SECTION_END_FIGURES = {"10.": "comparison_chart.png"}   # figures not referenced in the text


# ---------------------------------------------------------------- fonts
def register_fonts():
    base = "/System/Library/Fonts/Supplemental/"
    files = {"Body": "Arial.ttf", "Body-Bold": "Arial Bold.ttf",
             "Body-Italic": "Arial Italic.ttf", "Body-BoldItalic": "Arial Bold Italic.ttf"}
    alt = "/usr/share/fonts/truetype/dejavu/"
    alt_files = {"Body": "DejaVuSans.ttf", "Body-Bold": "DejaVuSans-Bold.ttf",
                 "Body-Italic": "DejaVuSans-Oblique.ttf", "Body-BoldItalic": "DejaVuSans-BoldOblique.ttf"}
    for folder, names in ((base, files), (alt, alt_files)):
        if all(os.path.exists(folder + f) for f in names.values()):
            for name, f in names.items():
                pdfmetrics.registerFont(TTFont(name, folder + f))
            pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold",
                                          italic="Body-Italic", boldItalic="Body-BoldItalic")
            return "Body"
    print("Note: Arial/DejaVu not found, using Helvetica (some symbols may not show).")
    return "Helvetica"


FONT = register_fonts()
BOLD = FONT + "-Bold" if FONT == "Body" else "Helvetica-Bold"


def style(name, **kw):
    base = dict(fontName=FONT, fontSize=10, leading=14, textColor=INK, spaceAfter=6)
    base.update(kw)
    return ParagraphStyle(name, **base)


S = {
    "body": style("body", alignment=TA_LEFT),
    "h1": style("h1", fontName=BOLD, fontSize=15, leading=19, textColor=NAVY, spaceBefore=14,
                spaceAfter=8),
    "h2": style("h2", fontName=BOLD, fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=10,
                spaceAfter=5),
    "bullet": style("bullet", spaceAfter=2),
    "cell": style("cell", fontSize=8.5, leading=11, spaceAfter=0),
    "cellhead": style("cellhead", fontName=BOLD, fontSize=8.5, leading=11, spaceAfter=0,
                      textColor=colors.white),
    "caption": style("caption", fontName=FONT + "-Italic" if FONT == "Body" else "Helvetica-Oblique",
                     fontSize=8.5, leading=11, textColor=MUTED, alignment=TA_CENTER, spaceAfter=10),
    "cover_title": style("cover_title", fontName=BOLD, fontSize=34, leading=40, textColor=NAVY,
                         alignment=TA_CENTER, spaceAfter=14),
    "cover_subtitle": style("cover_subtitle", fontName=BOLD, fontSize=14, leading=19, textColor=INK,
                            alignment=TA_CENTER, spaceAfter=16),
    "cover": style("cover", fontSize=11, leading=16, alignment=TA_CENTER, spaceAfter=4),
    "cover_small": style("cover_small", fontSize=9, leading=13, alignment=TA_CENTER, textColor=MUTED),
    "toc_title": style("toc_title", fontName=BOLD, fontSize=15, leading=19, textColor=NAVY, spaceAfter=12),
}


# ---------------------------------------------------------------- inline markdown
def inline(text):
    codes = []

    def keep_code(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep_code, text)
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", text)
    for i, code in enumerate(codes):
        esc = code.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        text = text.replace(f"\x00{i}\x00", f'<font name="Courier" size="8.5">{esc}</font>')
    return text


# ---------------------------------------------------------------- markdown blocks
def parse_blocks(lines):
    """Yield (kind, payload) blocks from markdown lines."""
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            yield "code", lines[i + 1:j]
            i = j + 1
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            yield f"h{level}", line[level:].strip()
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            yield "table", rows
        elif re.match(r"^- ", line) or re.match(r"^\d+\. ", line):
            numbered = bool(re.match(r"^\d+\. ", line))
            items = []
            while i < len(lines) and (re.match(r"^(- |\d+\. )", lines[i]) or
                                      (lines[i].startswith("  ") and lines[i].strip() and items)):
                if re.match(r"^(- |\d+\. )", lines[i]):
                    items.append(re.sub(r"^(- |\d+\. )", "", lines[i]).strip())
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            yield ("olist" if numbered else "ulist"), items
        elif line.strip() == "---":
            yield "hr", None
            i += 1
        else:
            para = [line.strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||```|- |\d+\. |---)", lines[i]):
                para.append(lines[i].strip())
                i += 1
            yield "para", para


# ---------------------------------------------------------------- flowables
def make_table(rows, font_size=8.5):
    ncols = max(len(r) for r in rows)
    rows = [r + [""] * (ncols - len(r)) for r in rows]
    weights = []
    for c in range(ncols):
        longest = max(len(re.sub(r"[*`]", "", r[c])) for r in rows)
        weights.append(max(6, min(longest, 55)))
    total = sum(weights)
    widths = [BODY_W * w / total for w in weights]
    data = [[Paragraph(inline(c), S["cellhead"] if ri == 0 else S["cell"]) for c in r]
            for ri, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    cmds = [("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
            ("BOX", (0, 0), (-1, -1), 0.6, LINE),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
    for r in range(2, len(data), 2):
        cmds.append(("BACKGROUND", (0, r), (-1, r), ZEBRA))
    t.setStyle(TableStyle(cmds))
    return t


def make_list(items, numbered):
    flow = [ListItem(Paragraph(inline(it), S["bullet"]), leftIndent=14) for it in items]
    kw = dict(bulletType="1", bulletFormat="%s.") if numbered else dict(bulletType="bullet", start="•")
    return ListFlowable(flow, leftIndent=14, bulletFontName=FONT, bulletFontSize=9,
                        bulletColor=NAVY, spaceAfter=6, **kw)


class Figures:
    def __init__(self):
        self.n = 0

    def next(self):
        self.n += 1
        return self.n

    def image(self, filename):
        path = os.path.join(CHARTS, filename)
        if not os.path.exists(path):
            print(f"Note: {path} missing, figure skipped (run the analysis scripts first).")
            return None, None
        n = self.next()
        img = Image(path)
        scale = BODY_W / img.imageWidth
        img.drawWidth, img.drawHeight = BODY_W, img.imageHeight * scale
        if img.drawHeight > 120 * mm:                     # keep tall charts reasonable
            k = 120 * mm / img.drawHeight
            img.drawWidth, img.drawHeight = img.drawWidth * k, img.drawHeight * k
        cap = Paragraph(f"<b>Figure {n}.</b> {inline(FIG_CAPTIONS.get(filename, filename))}", S["caption"])
        return n, KeepTogether([Spacer(1, 4), img, Spacer(1, 4), cap])


def architecture_diagram():
    """Block diagram of the proposed system (replaces the ASCII art in report.md)."""
    W, H = BODY_W, 270
    d = Drawing(W, H)
    sx = W / 482.0                                       # layout designed on a 482-pt width

    def box(x, y, w, h, text, fill=TINT, stroke=NAVY, bold=False, size=7.6, color=INK, dash=None):
        r = Rect(x * sx, y, w * sx, h, rx=4, ry=4, fillColor=fill, strokeColor=stroke, strokeWidth=0.8)
        if dash:
            r.strokeDashArray = dash
        d.add(r)
        parts = text.split("\n")
        lead = size + 2
        top = y + h / 2 + (len(parts) - 1) * lead / 2 - size / 3
        for k, part in enumerate(parts):
            d.add(String((x + w / 2) * sx, top - k * lead, part, fontName=BOLD if bold else FONT,
                         fontSize=size, fillColor=color, textAnchor="middle"))

    def arrow(x1, y1, x2, y2):
        x1, x2 = x1 * sx, x2 * sx
        d.add(Line(x1, y1, x2, y2, strokeColor=NAVY, strokeWidth=1))
        a = math.atan2(y2 - y1, x2 - x1)
        L, Wd = 5, 2.6
        p1 = (x2 - L * math.cos(a) + Wd * math.sin(a), y2 - L * math.sin(a) - Wd * math.cos(a))
        p2 = (x2 - L * math.cos(a) - Wd * math.sin(a), y2 - L * math.sin(a) + Wd * math.cos(a))
        d.add(Polygon([x2, y2, *p1, *p2], fillColor=NAVY, strokeColor=NAVY, strokeWidth=0.5))

    # pipeline row
    steps = ["Soil sample\ncollection", "Sensor\nmeasurement\n(pH & NPK)", "Arduino\nprocessing",
             "Data\nrecording", "Comparative\nanalysis", "Visualisation\n(graphs & tables)"]
    bw, gap, y0, bh = 68, 14.8, 222, 42
    for k, s in enumerate(steps):
        x = k * (bw + gap)
        box(x, y0, bw, bh, s, fill=colors.white, bold=True, size=7.4)
        if k:
            arrow(x - gap + 1, y0 + bh / 2, x - 1, y0 + bh / 2)

    # groups
    gy, gh = 4, 190
    for x, w, title in ((0, 92, "INPUT"), (110, 244, "SYSTEM SETUP"), (372, 110, "OUTPUT")):
        box(x, gy, w, gh, "", fill=colors.white, stroke=MUTED, dash=[3, 2])
        tw = len(title) * 5.6 + 16
        box(x + w / 2 - tw / 2, gy + gh - 9, tw, 18, title, fill=NAVY, stroke=NAVY, bold=True,
            size=7.6, color=colors.white)

    box(10, 70, 72, 60, "Soil samples\nfrom different\nsites")
    box(120, 118, 76, 36, "Soil pH sensor")
    box(120, 44, 76, 36, "Soil NPK sensor\n(N, P, K)\nvia RS485")
    box(214, 72, 58, 54, "Arduino\nUno", fill=NAVY, color=colors.white, bold=True, size=8.5)
    box(288, 118, 58, 36, "LCD display\n(live values)")
    box(288, 44, 58, 36, "Serial monitor\n(CSV data log)")
    box(380, 124, 94, 36, "Recorded pH and\nNPK values")
    box(380, 80, 94, 36, "Graphs\n(site comparison)")
    box(380, 36, 94, 36, "Soil health\nassessment")

    arrow(92, 100, 110, 100)
    arrow(196, 136, 214, 112)
    arrow(196, 62, 214, 86)
    arrow(272, 112, 288, 136)
    arrow(272, 86, 288, 62)
    arrow(354, 100, 372, 100)
    return d


# ---------------------------------------------------------------- document
class ReportDoc(BaseDocTemplate):
    def __init__(self, path, title):
        super().__init__(path, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                         topMargin=22 * mm, bottomMargin=20 * mm, title=title,
                         author="EVS project team, BMS Institute of Technology and Management",
                         subject="Low-cost sensor testing of soil pH and NPK across sites")
        self.short_title = title.split(":")[0]           # e.g. "SoilSense" in the page header
        frame = Frame(MARGIN, 20 * mm, BODY_W, PAGE_H - 42 * mm, id="body")
        cover_frame = Frame(MARGIN, 20 * mm, BODY_W, PAGE_H - 40 * mm, id="cover")
        self.addPageTemplates([PageTemplate("cover", [cover_frame], onPage=self.cover_page),
                               PageTemplate("body", [frame], onPage=self.body_page)])
        self._seq = 0

    def cover_page(self, c, doc):
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, PAGE_H - 26 * mm, PAGE_W, 26 * mm, stroke=0, fill=1)
        c.rect(0, 0, PAGE_W, 8 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont(BOLD, 11)
        c.drawCentredString(PAGE_W / 2, PAGE_H - 15 * mm, "BMS INSTITUTE OF TECHNOLOGY AND MANAGEMENT")
        c.restoreState()

    def body_page(self, c, doc):
        c.saveState()
        c.setStrokeColor(NAVY)
        c.setLineWidth(0.8)
        c.line(MARGIN, PAGE_H - 15 * mm, PAGE_W - MARGIN, PAGE_H - 15 * mm)
        c.setFont(FONT, 8)
        c.setFillColor(MUTED)
        c.drawString(MARGIN, PAGE_H - 13 * mm, self.short_title)
        c.drawRightString(PAGE_W - MARGIN, PAGE_H - 13 * mm, "EVS Project 2026-27")
        c.setStrokeColor(LINE)
        c.line(MARGIN, 14 * mm, PAGE_W - MARGIN, 14 * mm)
        c.drawString(MARGIN, 10 * mm, "Dept. of CSE, BMS Institute of Technology and Management")
        c.drawRightString(PAGE_W - MARGIN, 10 * mm, f"Page {doc.page}")
        c.restoreState()

    def beforeDocument(self):
        self._seq = 0                                    # same bookmark keys on every pass

    def afterFlowable(self, f):
        level = getattr(f, "toc_level", None)
        if level is None:
            return
        text = f.getPlainText()
        self._seq += 1
        key = f"sec{self._seq}"
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(text, key, level=level, closed=level > 0)
        self.notify("TOCEntry", (level, text, self.page, key))


def build():
    with open(SRC, encoding="utf-8") as f:
        lines = f.read().splitlines()

    hr = next(i for i, l in enumerate(lines) if l.strip() == "---")
    cover_lines, body_lines = lines[:hr], lines[hr + 1:]
    title = next(l[2:].strip() for l in cover_lines if l.startswith("# "))

    story = []
    # ---- cover
    story.append(Spacer(1, 40 * mm))
    for kind, payload in parse_blocks(cover_lines):
        if kind == "h1":
            name, _, subtitle = payload.partition(":")
            story.append(Paragraph(inline(name), S["cover_title"]))
            if subtitle:
                story.append(Paragraph(inline(subtitle.strip()), S["cover_subtitle"]))
            story.append(Spacer(1, 6))
        elif kind == "para":
            for line in payload:
                story.append(Paragraph(inline(line), S["cover"]))
            story.append(Spacer(1, 10))
        elif kind == "table":
            t = make_table(payload)
            t.hAlign = "CENTER"
            t._argW = [60 * mm, 40 * mm]
            story.append(Spacer(1, 6))
            story.append(t)
            story.append(Spacer(1, 16))
    story.append(Spacer(1, 30 * mm))
    story.append(Paragraph("Data: Soil Health Card scheme, Ministry of Agriculture and Farmers Welfare, "
                           "Government of India (soilhealth.dac.gov.in)", S["cover_small"]))
    story.append(NextPageTemplate("body"))
    story.append(PageBreak())

    # ---- contents
    story.append(Paragraph("Contents", S["toc_title"]))
    toc = TableOfContents()
    toc.levelStyles = [
        style("toc0", fontName=BOLD, fontSize=10, leading=15, leftIndent=0, firstLineIndent=0, spaceAfter=1),
        style("toc1", fontSize=9, leading=13, leftIndent=14, firstLineIndent=0, spaceAfter=0, textColor=MUTED),
    ]
    toc.dotsMinLevel = 0
    story.append(toc)
    story.append(PageBreak())

    # ---- body
    figs = Figures()
    section = None
    held = []          # headings waiting to be kept on the same page as what follows them

    def emit(flowable, whole=True):
        """Add a flowable; a held heading moves with it (or with its first part, if it splits)."""
        if held:
            story.extend([KeepTogether(held + [flowable])] if whole else held + [flowable])
            held.clear()
        else:
            story.append(flowable)

    def end_section():
        if section and section in SECTION_END_FIGURES:
            _, fig = figs.image(SECTION_END_FIGURES[section])
            if fig:
                story.append(fig)

    for kind, payload in parse_blocks(body_lines):
        if kind in ("h1", "h2"):
            end_section()
            section = payload.split(" ", 1)[0]
            if not held:
                story.append(CondPageBreak(45 * mm))
            p = Paragraph(inline(payload), S["h1"])
            p.toc_level = 0
            held.append(p)
        elif kind == "h3":
            if not held:
                story.append(CondPageBreak(30 * mm))
            p = Paragraph(inline(payload), S["h2"])
            p.toc_level = 1
            held.append(p)
        elif kind == "para":
            text = " ".join(payload)
            pending = []
            for m in re.finditer(r"\(Chart: `analysis/output/([\w\-]+\.png)`\.\)", text):
                pending.append(m.group(1))
            placed = []
            for name in pending:
                n, fig = figs.image(name)
                if fig:
                    text = text.replace(f"(Chart: `analysis/output/{name}`.)", f"(Figure {n}.)")
                    placed.append(fig)
                else:
                    text = text.replace(f"(Chart: `analysis/output/{name}`.)", "")
            para = Paragraph(inline(text), S["body"])
            is_label = text.rstrip().endswith(":") or re.fullmatch(r"\*\*[^*]+\*\*", text.strip())
            if is_label and not placed:
                held.append(para)          # lead-in line or bold label: keep with the block below
            else:
                emit(para)
                story.extend(placed)
        elif kind in ("ulist", "olist"):
            emit(make_list(payload, kind == "olist"))
        elif kind == "table":
            t = make_table(payload)
            # short tables stay on one page; long ones split with a repeated header row
            short = sum(len(c) for r in payload for c in r) < 1500
            if short:
                emit(t)                    # KeepTogether(held + [table]), or the table alone
                if story and story[-1] is t:
                    story[-1] = KeepTogether([Spacer(1, 2), t])
            else:
                emit(t, whole=False)
            story.append(Spacer(1, 8))
        elif kind == "code":
            if any("Arduino" in l for l in payload) and any("►" in l for l in payload):
                n = figs.next()
                diagram = [Spacer(1, 4), architecture_diagram(), Spacer(1, 6),
                           Paragraph(f"<b>Figure {n}.</b> System architecture of the proposed sensor-based "
                                     "soil testing system.", S["caption"])]
                if held:
                    story.append(KeepTogether(held + diagram))
                    held.clear()
                else:
                    story.append(KeepTogether(diagram))
            else:
                emit(Preformatted("\n".join(payload), style("pre", fontName="Courier", fontSize=8, leading=10)))
    end_section()

    doc = ReportDoc(OUT, title)
    doc.multiBuild(story)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
