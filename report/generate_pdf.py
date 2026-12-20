"""Generate the professional final-report PDF for the CKD data mining project.

Design: dark navy/teal/violet palette matching the project presentation,
light academic body pages, cover page, table of contents, styled tables,
captioned figures, page numbers and footer.

Optional Arabic team names are rendered when arabic-reshaper, python-bidi
and a Noto Sans Arabic font are available; otherwise English names are used.
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "report" / "Final_Report.pdf"
CHARTS1 = ROOT / "outputs" / "stage1_qa_followup" / "charts"
CHARTS2 = ROOT / "outputs" / "stage2" / "charts"
SHOTS = ROOT / "report" / "screenshots"

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

NAVY = colors.HexColor("#0B1226")
NAVY2 = colors.HexColor("#131E3A")
TEAL = colors.HexColor("#14B8A6")
TEAL_BRIGHT = colors.HexColor("#2DD4BF")
VIOLET = colors.HexColor("#7C6CF0")
PINK = colors.HexColor("#F472B6")
INK = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#64748B")
LIGHT = colors.HexColor("#F1F5F9")
LIGHT2 = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
WHITE = colors.white

# ---------------------------------------------------------------- Arabic names
ARABIC_OK = False
try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    for _name, _file in [
        ("NotoArabic", "NotoSansArabic-Regular.ttf"),
        ("NotoArabic-Bold", "NotoSansArabic-Bold.ttf"),
    ]:
        for _dir in ("/usr/share/fonts/truetype/noto", "/usr/share/fonts"):
            _p = Path(_dir) / _file
            if _p.exists():
                pdfmetrics.registerFont(TTFont(_name, str(_p)))
                break
    ARABIC_OK = "NotoArabic" in pdfmetrics.getRegisteredFontNames()
except Exception:
    ARABIC_OK = False


def ar(text: str) -> str:
    """Shape Arabic text for ReportLab (no-op fallback handled by caller)."""
    return get_display(arabic_reshaper.reshape(text))


TEAM = [
    ("Ziyad Sayed Abdel Tawab Mohamed", "زياد سيد عبدالتواب محمد"),
    ("Ahmed Abbas Hussein Ahmed", "أحمد عباس حسين احمد"),
    ("Omar Ahmed Abdelaziz Ali", "عمر احمد عبدالعزيز علي"),
    ("Mohamed Hussein Elsayed Omar", "محمد حسين السيد عمر"),
]

# ---------------------------------------------------------------- styles
_ss = getSampleStyleSheet()


def st(name, **kw):
    base = kw.pop("parent", _ss["Normal"])
    return ParagraphStyle(name, parent=base, **kw)


S = {
    "body": st("Body", fontName="Helvetica", fontSize=10.5, leading=16,
               alignment=TA_JUSTIFY, textColor=INK, spaceAfter=7),
    "body_left": st("BodyLeft", fontName="Helvetica", fontSize=10.5, leading=16,
                    textColor=INK, spaceAfter=7),
    "h1": st("H1", fontName="Helvetica-Bold", fontSize=16, leading=20,
             textColor=NAVY, spaceBefore=16, spaceAfter=4, keepWithNext=1),
    "h2": st("H2", fontName="Helvetica-Bold", fontSize=12.5, leading=16,
             textColor=NAVY2, spaceBefore=12, spaceAfter=4, keepWithNext=1),
    "caption": st("Caption", fontName="Helvetica-Oblique", fontSize=9, leading=12,
                  alignment=TA_CENTER, textColor=MUTED, spaceBefore=4, spaceAfter=12),
    "table_cell": st("TC", fontName="Helvetica", fontSize=9.5, leading=11.2, textColor=INK),
    "table_head": st("TH", fontName="Helvetica-Bold", fontSize=9.5, leading=11.2,
                     textColor=WHITE, alignment=TA_CENTER),
    "toc_title": st("TocTitle", fontName="Helvetica-Bold", fontSize=18, leading=22,
                    textColor=NAVY, spaceAfter=6),
    "cover_kicker": st("CoverKicker", fontName="Helvetica-Bold", fontSize=10, leading=14,
                       textColor=TEAL_BRIGHT, alignment=TA_LEFT),
    "cover_title": st("CoverTitle", fontName="Helvetica-Bold", fontSize=30, leading=37,
                      textColor=WHITE),
    "cover_sub": st("CoverSub", fontName="Helvetica", fontSize=13, leading=19,
                    textColor=colors.HexColor("#A5B4CF")),
    "cover_label": st("CoverLabel", fontName="Helvetica-Bold", fontSize=9, leading=12,
                      textColor=TEAL_BRIGHT),
    "cover_text": st("CoverText", fontName="Helvetica", fontSize=11.5, leading=16,
                     textColor=WHITE),
    "cover_muted": st("CoverMuted", fontName="Helvetica", fontSize=11, leading=15,
                      textColor=colors.HexColor("#A5B4CF")),
    "kpi_value": st("KpiValue", fontName="Helvetica-Bold", fontSize=17, leading=20,
                    alignment=TA_CENTER, textColor=NAVY),
    "kpi_label": st("KpiLabel", fontName="Helvetica", fontSize=8.5, leading=11,
                    alignment=TA_CENTER, textColor=MUTED),
    "callout": st("Callout", fontName="Helvetica", fontSize=10, leading=15, textColor=INK),
    "ref": st("Ref", fontName="Helvetica", fontSize=9.5, leading=14, textColor=INK,
              leftIndent=14, firstLineIndent=-14, spaceAfter=4),
    "code": st("Code", fontName="Courier", fontSize=9.5, leading=14, textColor=INK),
}
if ARABIC_OK:
    S["cover_ar"] = st("CoverAr", fontName="NotoArabic-Bold", fontSize=13, leading=19,
                       textColor=WHITE, alignment=TA_RIGHT)


def p(text, style="body"):
    return Paragraph(text, S[style])


def h1(text):
    return [Paragraph(text, S["h1"]),
            HRFlowable(width="100%", thickness=1.6, color=TEAL, spaceAfter=9, spaceBefore=0)]


def h2(text):
    return Paragraph(text, S["h2"])


def bullets(items):
    return ListFlowable(
        [ListItem(p(t, "body_left"), leftIndent=14) for t in items],
        bulletType="bullet", start="•", leftIndent=16, bulletFontSize=9,
        bulletColor=TEAL,
    )


def numbered(items):
    return ListFlowable(
        [ListItem(p(t, "body_left"), leftIndent=16) for t in items],
        bulletType="1", leftIndent=20, bulletFontSize=10, bulletColor=NAVY,
    )


def styled_table(data, col_widths, align_center_from=1, highlight_row=None):
    """data: list of rows of strings; first row is the header."""
    rows = []
    for r, row in enumerate(data):
        cells = []
        for c, val in enumerate(row):
            if r == 0:
                cells.append(Paragraph(str(val), S["table_head"]))
            else:
                style = ParagraphStyle(
                    f"tc{r}{c}", parent=S["table_cell"],
                    alignment=TA_CENTER if c >= align_center_from else TA_LEFT,
                    fontName="Helvetica-Bold" if r == highlight_row else "Helvetica",
                )
                cells.append(Paragraph(str(val), style))
        rows.append(cells)
    table = Table(rows, colWidths=col_widths, repeatRows=1, hAlign="CENTER")
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT2]),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
    ]
    if highlight_row:
        style += [
            ("BACKGROUND", (0, highlight_row), (-1, highlight_row),
             colors.HexColor("#CCFBF1")),
            ("LINEABOVE", (0, highlight_row), (-1, highlight_row), 1.2, TEAL),
            ("LINEBELOW", (0, highlight_row), (-1, highlight_row), 1.2, TEAL),
        ]
    table.setStyle(TableStyle(style))
    return table


def figure(path: Path, caption: str, width_frac=0.92):
    if not path.exists():
        return []
    from PIL import Image as PILImage

    with PILImage.open(path) as im:
        iw, ih = im.size
    w = CONTENT_W * width_frac
    h = w * ih / iw
    max_h = 150 * mm
    if h > max_h:
        h = max_h
        w = h * iw / ih
    img = Image(str(path), width=w, height=h)
    img.hAlign = "CENTER"
    framed = Table([[img]], hAlign="CENTER")
    framed.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("BACKGROUND", (0, 0), (-1, -1), WHITE),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return [KeepTogether([framed, p(caption, "caption")])]


def callout(title, text, accent=TEAL):
    inner = [[p(f"<b>{title}</b><br/>{text}", "callout")]]
    t = Table(inner, colWidths=[CONTENT_W - 14], hAlign="CENTER")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT2),
        ("LINEBEFORE", (0, 0), (0, -1), 3.5, accent),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]))
    return [Spacer(1, 4), t, Spacer(1, 10)]


def kpi_row():
    data = [
        [p("6,326", "kpi_value"), p("74.6%", "kpi_value"),
         p("77.3%", "kpi_value"), p("0.807", "kpi_value")],
        [p("known-stage records<br/>analysed", "kpi_label"),
         p("test Accuracy<br/>(Decision Tree)", "kpi_label"),
         p("test Recall<br/>423 of 547 detected", "kpi_label"),
         p("test ROC-AUC<br/>(Decision Tree)", "kpi_label")],
    ]
    t = Table(data, colWidths=[CONTENT_W / 4] * 4, hAlign="CENTER")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT2),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("LINEABOVE", (0, 0), (-1, 0), 2.5, TEAL),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
    ]))
    return [Spacer(1, 6), t, Spacer(1, 12)]


# ---------------------------------------------------------------- page drawing
def draw_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    # top accent stripes (presentation palette)
    stripes = [TEAL_BRIGHT, colors.HexColor("#38BDF8"),
               colors.HexColor("#818CF8"), VIOLET, PINK]
    sw = PAGE_W / len(stripes)
    for i, c in enumerate(stripes):
        canvas.setFillColor(c)
        canvas.rect(i * sw, PAGE_H - 7, sw, 7, stroke=0, fill=1)
    # decorative circles, top-right and bottom-left
    canvas.setFillColor(colors.HexColor("#10203F"))
    canvas.circle(PAGE_W + 30, PAGE_H - 60, 150, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#0E2A33"))
    canvas.circle(PAGE_W + 30, PAGE_H - 60, 105, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#1B1440"))
    canvas.circle(-40, 40, 130, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#A5B4CF"))
    canvas.setFont("Helvetica", 9)
    canvas.drawString(MARGIN, 16 * mm,
                      "Data Mining  •  Final Project Report  •  Assiut University")
    canvas.restoreState()


def draw_body(canvas, doc):
    canvas.saveState()
    # header
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, PAGE_H - 13 * mm,
                      "CKD Classification & Interactive Data Mining Application")
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 13 * mm, "Data Mining")
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN, PAGE_H - 15 * mm, PAGE_W - MARGIN, PAGE_H - 15 * mm)
    canvas.setStrokeColor(TEAL)
    canvas.setLineWidth(1.6)
    canvas.line(MARGIN, PAGE_H - 15 * mm, MARGIN + 34 * mm, PAGE_H - 15 * mm)
    # footer
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN, 15 * mm, PAGE_W - MARGIN, 15 * mm)
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, 10.5 * mm,
                      "Faculty of Computers and Information — Assiut University")
    canvas.drawRightString(PAGE_W - MARGIN, 10.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


class ReportDoc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style = flowable.style.name
            if style == "H1":
                self.notify("TOCEntry", (0, flowable.getPlainText(), self.page))
            elif style == "H2":
                self.notify("TOCEntry", (1, flowable.getPlainText(), self.page))


# ---------------------------------------------------------------- story
def cover_story():
    story = [Spacer(1, 34 * mm),
             p("DATA MINING &nbsp;•&nbsp; FINAL PROJECT", "cover_kicker"),
             Spacer(1, 6 * mm),
             p('Interactive Data Mining <font color="#2DD4BF">Application</font><br/>'
               'CKD Classification <font color="#A78BFA">Case Study</font>', "cover_title"),
             Spacer(1, 6 * mm),
             p("Chronic Kidney Disease dataset classification with leakage-controlled "
               "preprocessing, model comparison, and a general-purpose analysis "
               "application — proven on real NHANES 2021–2023 data without leaking "
               "the answer.", "cover_sub"),
             Spacer(1, 14 * mm),
             p("TEAM", "cover_label"),
             Spacer(1, 3 * mm)]
    accents = [TEAL_BRIGHT, colors.HexColor("#38BDF8"), VIOLET, PINK]
    rows = []
    for (en, arabic), accent in zip(TEAM, accents):
        if ARABIC_OK:
            cell = Paragraph(ar(arabic), S["cover_ar"])
        else:
            cell = p(en, "cover_text")
        rows.append([cell])
    team = Table(rows, colWidths=[88 * mm], hAlign="LEFT")
    tstyle = [
        ("BACKGROUND", (0, 0), (-1, -1), NAVY2),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#2A3A63")),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#2A3A63")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]
    for i, accent in enumerate(accents):
        tstyle.append(("LINEAFTER", (0, i), (0, i), 3, accent))
    team.setStyle(TableStyle(tstyle))

    course = Table(
        [[p("COURSE", "cover_label")],
         [p("<b>Data Mining</b>", "cover_text")],
         [p("Faculty of Computers and Information<br/>Assiut University", "cover_muted")]],
        colWidths=[62 * mm], hAlign="LEFT")
    course.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY2),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#2A3A63")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]))
    combo = Table([[team, course]], colWidths=[94 * mm, 66 * mm], hAlign="LEFT")
    combo.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 6),
        ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    kpi = Table(
        [[p("<b>6,326</b>", "cover_text"), p("<b>74.6%</b>", "cover_text"),
          p("<b>77.3%</b>", "cover_text"), p("<b>48,842</b>", "cover_text")],
         [p("known-stage records", "cover_muted"), p("test Accuracy", "cover_muted"),
          p("test Recall (423/547)", "cover_muted"),
          p("UCI Adult rows tested", "cover_muted")]],
        colWidths=[40 * mm] * 4, hAlign="LEFT")
    kpi.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 2, TEAL_BRIGHT),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story += [combo, Spacer(1, 14 * mm), kpi,
              NextPageTemplate("body"), PageBreak()]
    return story


def toc_story():
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle("toc1", fontName="Helvetica-Bold", fontSize=10.5, leading=12.4,
                       textColor=NAVY, leftIndent=0, firstLineIndent=0),
        ParagraphStyle("toc2", fontName="Helvetica", fontSize=9.5, leading=11.2,
                       textColor=INK, leftIndent=16, firstLineIndent=0),
    ]
    toc.dotsMinLevel = 0
    return [p("Contents", "toc_title"),
            HRFlowable(width="100%", thickness=1.6, color=TEAL, spaceAfter=10),
            toc, PageBreak()]


def front_story():
    s = []
    s += h1("Abstract")
    s.append(p(
        "This project applies data cleaning, exploratory data analysis (EDA), "
        "preprocessing, and binary classification to NHANES 2021–2023 records for an "
        "operational chronic kidney disease (CKD) dataset label, and delivers an "
        "interactive Streamlit application that performs the same workflow on any "
        "uploaded dataset. The original source contained 11,933 rows and 29 columns. "
        "Records whose CKD stage was <i>Unknown</i> (5,607 rows, 46.99%) were removed "
        "before analysis, leaving 6,326 known-stage records: 3,592 labelled "
        "<i>No CKD</i> (56.78%) and 2,734 labelled <i>Stage 1–5</i> (43.22%). Under the "
        "approved operational rule, the target <font face='Courier'>ckd_present</font> "
        "is 0 for <i>No CKD</i> and 1 for stages 1 through 5. Because the documented "
        "derivation of the stage label is unavailable, this target is a dataset "
        "classification rule, not a validated medical diagnosis — a distinction the "
        "whole project is careful to maintain."))
    s.append(p(
        "Direct renal measurements and stage components (eGFR, serum creatinine, "
        "albumin–creatinine ratio, urine albumin, urine creatinine) were excluded "
        "from training to prevent target leakage. An 80/20 stratified split produced "
        "5,060 training rows and 1,266 test rows. Six classifiers — Dummy baseline, "
        "Logistic Regression, KNN, Decision Tree, Random Forest, and Gradient "
        "Boosting — were compared with identical, reproducible preprocessing "
        "pipelines. The Decision Tree was selected by five-fold cross-validation F1 "
        "on the training data (not by test-set performance) and achieved test "
        "Accuracy 74.6%, Precision 68.1%, Recall 77.3% (423 of 547 positive records "
        "detected), F1 72.4%, and ROC-AUC 0.807. Finally, the general-purpose "
        "application was exercised end-to-end on the real UCI Adult dataset "
        "(48,842 rows × 15 columns), confirming that the workflow is not hard-coded "
        "to the CKD data."))
    s += kpi_row()
    s.append(p("<b>Keywords:</b> data mining, chronic kidney disease, NHANES, data "
               "cleaning, exploratory data analysis, leakage prevention, "
               "classification, ensemble learning, Streamlit.", "body_left"))

    s += h1("1 &nbsp; Introduction")
    s.append(p(
        "Chronic kidney disease is a long-term condition in which the kidneys "
        "gradually lose their ability to filter blood. In clinical practice it is "
        "assessed from laboratory measurements — most commonly estimated glomerular "
        "filtration rate (eGFR) and urine albumin — interpreted over time and in "
        "medical context. This project does <b>not</b> attempt clinical diagnosis. "
        "Instead, it investigates a data-mining question: <i>can routine demographic, "
        "survey, and laboratory fields reproduce a binary CKD label already present "
        "in a real survey dataset, when every field that directly defines that label "
        "is withheld from the model?</i>"))
    s.append(p(
        "Answering that question honestly requires more than training a classifier. "
        "Almost half of the source records carry an <i>Unknown</i> stage yet were "
        "labelled positive, several survey questions produce structural "
        "(“not applicable”) missing values that must not be treated as ordinary "
        "missing data, and the most predictive columns are precisely the ones that "
        "would leak the answer. The project therefore treats cleaning, leakage "
        "control, and evaluation discipline as first-class results alongside the "
        "model itself."))
    s.append(p("The main goals of the project are to:"))
    s.append(numbered([
        "clean and describe the NHANES-derived dataset, documenting every decision;",
        "prevent target and diagnostic-feature leakage by construction;",
        "compare classification models — including ensemble methods — using "
        "reproducible preprocessing and cross-validated model selection;",
        "provide an interactive, general-purpose data-analysis web application "
        "covering exploration, cleaning, visualisation, preprocessing, modelling, "
        "prediction, and export;",
        "demonstrate the application on a real dataset outside the CKD domain.",
    ]))
    s += callout(
        "Scope statement.",
        "Throughout this report, “CKD” refers to the operational dataset label "
        "described in Section 2. Predictions are model probabilities for that label. "
        "Nothing in this project is a medical diagnosis or a substitute for clinical "
        "assessment.", accent=VIOLET)
    return s


def dataset_story():
    s = []
    s += h1("2 &nbsp; Dataset")
    s.append(h2("2.1 &nbsp; Source data"))
    s.append(p(
        "The project source file is <font face='Courier'>data/CKD_NHANES_2021_2023.csv</font>, "
        "derived from the National Health and Nutrition Examination Survey (NHANES) "
        "2021–2023 cycle. It contains 11,933 rows and 29 columns covering "
        "demographics (age, gender, ethnicity, education, poverty–income ratio), body "
        "measurements (BMI, weight, height, blood pressure), blood and urine "
        "laboratory results, and survey answers about diabetes and smoking. The "
        "original file was never modified during cleaning; all transformations write "
        "new outputs."))
    s.append(h2("2.2 &nbsp; Operational target"))
    s.append(p(
        "The target is not inferred from laboratory thresholds in this project. It "
        "follows the stage label already present in the source file:"))
    s.append(bullets([
        "<font face='Courier'>ckd_stage = \"No CKD\"</font> → "
        "<font face='Courier'>ckd_present = 0</font>;",
        "<font face='Courier'>ckd_stage = \"Stage 1\" … \"Stage 5\"</font> → "
        "<font face='Courier'>ckd_present = 1</font>;",
        "<font face='Courier'>ckd_stage = \"Unknown\"</font> → record removed before "
        "analysis.",
    ]))
    s.append(p(
        "The <i>Unknown</i> rule matters: 5,607 records (46.99% of the source) had an "
        "unknown stage but were nevertheless labelled <font face='Courier'>ckd_present = 1</font> "
        "in the raw file. Training on those labels would teach the model to reproduce "
        "missing-data patterns rather than kidney-disease patterns. Removing them is "
        "the single most important cleaning decision in the project. The source "
        "derivation of <font face='Courier'>ckd_stage</font> is not documented in the "
        "project files, so the resulting target is an operational dataset rule, not "
        "an independently verified diagnosis."))
    s.append(h2("2.3 &nbsp; Cleaned dataset at a glance"))
    s.append(styled_table(
        [["", "Rows", "Share"],
         ["Original source", "11,933", "100%"],
         ["Removed: Unknown stage", "5,607", "46.99%"],
         ["Analysed (known stage)", "6,326", "53.01%"],
         ["&nbsp;&nbsp;• Label 0 — No CKD", "3,592", "56.78% of analysed"],
         ["&nbsp;&nbsp;• Label 1 — Stage 1–5", "2,734", "43.22% of analysed"]],
        [CONTENT_W * 0.52, CONTENT_W * 0.2, CONTENT_W * 0.28]))
    s.append(p("Table 1: From source file to analysed dataset. Shares describe the "
               "cleaned sample only and must not be read as population prevalence, "
               "because NHANES sampling weights were not applied.", "caption"))
    s.append(p(
        "The classes are moderately balanced (57/43), so no resampling technique "
        "such as SMOTE was required. The cleaned dataset retains all 29 columns for "
        "analysis; the modelling pipeline later selects only the approved feature "
        "subset (Section 5). No complete duplicate rows and no duplicate "
        "<font face='Courier'>participant_id</font> values remained after cleaning."))
    s.append(h2("2.4 &nbsp; Key variable meanings"))
    s.append(styled_table(
        [["Variable", "Meaning", "Used for training?"],
         ["Age, BMI, blood pressure", "Demographics and body measurements", "Yes"],
         ["Diabetes / smoking answers", "Survey responses (with skip patterns)", "Yes"],
         ["BUN (blood urea nitrogen)", "Blood measurement; timing undocumented",
          "No — ablation only"],
         ["eGFR", "Estimated glomerular filtration rate", "No — leakage"],
         ["Serum creatinine", "Creatinine in blood", "No — leakage"],
         ["Albumin–creatinine ratio", "Urine albumin ÷ urine creatinine", "No — leakage"],
         ["Urine albumin / creatinine", "Components of the ratio above", "No — leakage"]],
        [CONTENT_W * 0.34, CONTENT_W * 0.42, CONTENT_W * 0.24],
        align_center_from=2))
    s.append(p("Table 2: Principal variables and their role in modelling.", "caption"))
    return s


def cleaning_story():
    s = []
    s += h1("3 &nbsp; Data Cleaning")
    s.append(p(
        "Cleaning was driven by the structure of NHANES survey data rather than by "
        "generic rules. Four issues required explicit handling: unknown-stage "
        "labels (Section 2.2), special response codes, structural missing values, "
        "and extreme laboratory values."))
    s.append(h2("3.1 &nbsp; Special response codes"))
    s.append(p(
        "NHANES questionnaires encode <i>Refused</i> as 7 and <i>Don't know</i> as 9 "
        "for many items. Left in place, a model would read “9” as a real quantity. "
        "Where the official code meaning supported that interpretation, these values "
        "were converted to missing and counted: for example "
        "<font face='Courier'>diabetes_diagnosed</font> contained 4 values of 9, "
        "<font face='Courier'>diabetes_pills</font> 7 values of 9, "
        "<font face='Courier'>ever_smoked</font> 7 values of 7 and 7 values of 9, and "
        "<font face='Courier'>education_level</font> 11 values of 9. Genuine "
        "categories such as a “borderline” diabetes answer were preserved as their "
        "own category."))
    s.append(h2("3.2 &nbsp; Structural missing values (skip patterns)"))
    s.append(p(
        "Some questions are only asked when a previous answer makes them relevant: "
        "insulin use and diabetes pills are asked of people with diabetes, and "
        "current-smoker status is asked of people who have smoked. An empty cell "
        "there usually means <i>not applicable</i>, not <i>unknown</i>. The cleaning "
        "stage audited these skip patterns and kept three situations distinct — "
        "answered, not applicable, and eligibility unknown — instead of silently "
        "imputing a median or a “No”. One case could not be fully resolved: "
        "eligibility for <font face='Courier'>diabetes_pills</font> also depends on a "
        "pre-diabetes answer that is absent from the file, so those cells were left "
        "explicitly unresolved rather than guessed."))
    s.append(p(
        "Overall, source missing cells numbered 114,393; after removing "
        "unknown-stage records and applying the response-code updates, the Stage 1 "
        "cleaned dataset reported 17,686 missing cells, concentrated in the "
        "skip-pattern survey columns rather than in the laboratory measurements."))
    s += figure(CHARTS1 / "missingness_top15.png",
                "Figure 1: Columns with the most missing values after cleaning. "
                "Missingness is concentrated in skip-pattern survey items.", 0.88)
    s.append(h2("3.3 &nbsp; Outliers"))
    s.append(p(
        "Outliers were identified with the interquartile-range (IQR) rule and "
        "reported, but <b>not deleted</b>. In laboratory data, an extreme value is "
        "often a genuinely sick participant rather than an error, and deleting such "
        "records would bias the sample toward health. Urine albumin, for instance, "
        "is strongly right-skewed: its mean differs greatly between classes while "
        "its median differs modestly (Section 4). The analysis therefore reports "
        "both mean and median, uses a log scale for visualisation, and lets the "
        "modelling pipeline handle scale through median imputation and, where the "
        "model requires it, standardisation."))
    s.append(h2("3.4 &nbsp; Duplicates and consistency"))
    s.append(p(
        "Exact duplicate rows and duplicate participant identifiers were checked "
        "and none remained in the cleaned data. Categorical values were audited for "
        "inconsistent spellings, and column types were verified so that numeric "
        "measurements are numeric and survey answers remain categorical — education, "
        "in particular, is treated as a category rather than an invented ordinal "
        "scale."))
    return s


def eda_story():
    s = []
    s += h1("4 &nbsp; Exploratory Data Analysis and Visualisation")
    s.append(p(
        "Exploratory data analysis (EDA) was performed before any modelling, to "
        "understand distributions, relationships, and data-quality problems while "
        "they could still influence cleaning and preprocessing choices. This "
        "section summarises the findings that mattered; the application (Section 7) "
        "exposes the same analyses interactively for any dataset."))
    s.append(h2("4.1 &nbsp; Target and stage distributions"))
    s.append(p(
        "The cleaned data contain 3,592 <i>No CKD</i> records and 2,734 records "
        "across stages 1–5. Stage 2 is by far the largest positive stage with 1,875 "
        "records, while the advanced stages are comparatively rare. Two consequences "
        "follow. First, the binary problem is moderately balanced and suitable for "
        "standard classifiers without resampling. Second, a model that performs well "
        "on the binary label is mostly distinguishing <i>No CKD</i> from early-stage "
        "records; it should not be described as detecting advanced kidney failure."))
    s += figure(CHARTS1 / "target_distribution.png",
                "Figure 2: Binary target distribution after removing Unknown-stage "
                "records (3,592 vs 2,734).", 0.78)
    s += figure(CHARTS1 / "stage_distribution.png",
                "Figure 3: Records per CKD stage label. Stage 2 dominates the "
                "positive class.", 0.88)
    s.append(h2("4.2 &nbsp; How the classes differ"))
    s.append(styled_table(
        [["Variable", "Label 0 mean", "Label 1 mean", "Label 0 median", "Label 1 median"],
         ["Age (years)", "38.92", "61.38", "37.00", "65.00"],
         ["BMI", "28.58", "29.73", "27.10", "28.60"],
         ["BUN", "12.77", "17.15", "12.00", "16.00"],
         ["Urine albumin", "11.45", "66.95", "8.45", "11.59"]],
        [CONTENT_W * 0.28] + [CONTENT_W * 0.18] * 4))
    s.append(p("Table 3: Selected numerical comparisons by class. Urine albumin is "
               "shown for understanding only; it is excluded from training.", "caption"))
    s.append(p(
        "Age is the clearest demographic separator: the median participant labelled "
        "positive is 65, against 37 for the negative class, consistent with kidney "
        "function declining with age. BMI differs only slightly. BUN (blood urea "
        "nitrogen) is higher in the positive class, which is expected physiologically "
        "but — as Section 5 explains — its undocumented timing keeps it out of the "
        "primary model. Urine albumin illustrates why EDA must look beyond means: "
        "the class means (11.45 vs 66.95) suggest a dramatic difference, while the "
        "medians (8.45 vs 11.59) show that most participants in both classes have "
        "low values and a long right tail drives the mean. A log-scale plot makes "
        "that structure readable."))
    s += figure(CHARTS1 / "age_vs_target.png",
                "Figure 4: Age distribution by class. Positive records skew "
                "substantially older.", 0.84)
    s += figure(CHARTS1 / "urine_albumin_log1p.png",
                "Figure 5: Urine albumin on a log1p scale, which compresses the long "
                "right tail so the bulk of the distribution becomes visible.", 0.84)
    s.append(h2("4.3 &nbsp; Correlations"))
    s.append(p(
        "The strongest Pearson correlation with the target is eGFR (−0.687), "
        "followed by age (0.537), BUN (0.377), and serum creatinine (0.343). This "
        "ordering is itself a leakage warning: the top correlates are the renal "
        "measurements from which a CKD stage is normally derived. Correlation was "
        "used here for understanding and for justifying exclusions — never as proof "
        "of causation, since age alone confounds most of these relationships."))
    s += figure(CHARTS1 / "correlation_heatmap.png",
                "Figure 6: Correlation heatmap of numeric variables. Correlation "
                "describes association, not causation.", 0.94)
    s.append(h2("4.4 &nbsp; Visualisation in the application"))
    s.append(p(
        "Beyond the fixed charts above, the application's Visualisation page lets "
        "the user choose columns and chart type — histogram, bar, box plot, "
        "scatter, line, count plot, and correlation heatmap — with an optional "
        "log scale for highly skewed values, labelled axes, and a dark theme "
        "interface. Charts are generated from whichever dataset is loaded, with no "
        "CKD-specific column assumptions."))
    return s


def preprocessing_story():
    s = []
    s += h1("5 &nbsp; Leakage Control and Preprocessing")
    s.append(h2("5.1 &nbsp; Leakage control"))
    s.append(p(
        "Data leakage occurs when information that would not legitimately be "
        "available at prediction time — above all, information from which the target "
        "was constructed — is allowed into training. It produces impressive but "
        "meaningless scores. Because a CKD stage is normally derived from eGFR and "
        "albumin–creatinine ratio, those fields and their components were prohibited "
        "as training inputs, together with identifiers and the label columns "
        "themselves:"))
    s.append(styled_table(
        [["Excluded column", "Reason"],
         ["participant_id", "Identifier; carries no generalisable signal"],
         ["ckd_stage, ckd_present", "The label and its source"],
         ["egfr", "Renal function measure used to stage CKD"],
         ["serum_creatinine", "Direct renal laboratory measurement"],
         ["albumin_creatinine_ratio", "Urine marker used to stage CKD"],
         ["urine_albumin, urine_creatinine", "Components of the ratio above"],
         ["blood_urea_nitrogen (BUN)", "Timing/derivation undocumented; ablation only"]],
        [CONTENT_W * 0.42, CONTENT_W * 0.58], align_center_from=99))
    s.append(p("Table 4: Columns prohibited from training, and why. The list is "
               "based on what the columns are, not on feature importance.", "caption"))
    s.append(p(
        "The remaining 13 approved features are demographics, body measurements, "
        "blood pressure, selected blood results, and the diabetes/smoking survey "
        "answers. Excluding the diagnostic measurements certainly lowers the "
        "achievable score compared with a leaky model; that is the point. The "
        "reported performance is the performance of the legitimate features."))
    s.append(h2("5.2 &nbsp; Train/test split"))
    s.append(p(
        "The 6,326 cleaned records were split 80/20 with stratification and "
        "<font face='Courier'>random_state=42</font>: 5,060 training rows (2,873 "
        "label 0; 2,187 label 1) and 1,266 test rows (719 label 0; 547 label 1). "
        "Stratification keeps the class proportions nearly identical in both "
        "partitions, so neither is accidentally easier. The fixed random state "
        "makes the split reproducible; it is not a quality parameter, and no result "
        "was selected by trying different splits. The test set was touched only for "
        "final reporting."))
    s.append(h2("5.3 &nbsp; Imputation, encoding, and scaling"))
    s.append(p(
        "All preprocessing lives inside a scikit-learn <font face='Courier'>Pipeline</font> "
        "with a <font face='Courier'>ColumnTransformer</font>, so the exact same "
        "transformations — fitted on training data only — are applied to the test "
        "set and to any future prediction input. This structure prevents a subtle "
        "form of leakage in which imputation or scaling statistics are computed over "
        "the full dataset before splitting."))
    s.append(bullets([
        "<b>Numeric missing values</b> are imputed with the training-set median, "
        "which is robust to the skewed laboratory distributions seen in EDA.",
        "<b>Categorical missing values</b> become an explicit <i>Unknown</i> "
        "category, preserving the information that the question was unanswered or "
        "not applicable, instead of inventing an answer.",
        "<b>Encoding</b> uses one-hot encoding with unknown-category handling, "
        "because categories such as ethnicity and education have no natural order "
        "that label encoding would falsely imply.",
        "<b>Scaling</b> (standardisation) is applied for Logistic Regression and "
        "KNN, whose geometry depends on feature scale; tree-based models do not "
        "require it and receive unscaled values.",
        "<b>Class imbalance</b> needed no treatment at a 57/43 split; no SMOTE or "
        "class weighting was used.",
        "<b>Hyperparameters</b> were tuned by grid search using only the training "
        "data with five-fold stratified cross-validation.",
    ]))
    return s


def modeling_story():
    s = []
    s += h1("6 &nbsp; Machine Learning, Ensemble Methods, and Evaluation")
    s.append(h2("6.1 &nbsp; Models compared"))
    s.append(p(
        "Six classifiers were trained through identical preprocessing pipelines so "
        "that differences in score reflect the models, not the data preparation: a "
        "Dummy baseline (always predicts the majority class), Logistic Regression "
        "(linear), K-Nearest Neighbours (distance-based), a single Decision Tree "
        "(interpretable rules), Random Forest (bagged tree ensemble), and Gradient "
        "Boosting (sequential tree ensemble). The application additionally offers a "
        "Soft Voting ensemble that averages the predicted probabilities of its "
        "member models (Section 7)."))
    s.append(h2("6.2 &nbsp; Evaluation metrics"))
    s.append(p(
        "Accuracy alone is a weak summary for a screening-style problem, so five "
        "metrics are reported. <b>Precision</b> is the share of predicted positives "
        "that are truly positive; <b>Recall</b> is the share of actual positives the "
        "model detects; <b>F1</b> balances the two; and <b>ROC-AUC</b> measures "
        "ranking quality across all probability thresholds. Recall deserves special "
        "weight here: in a screening context, missing a positive case is generally "
        "costlier than a false alarm that a confirmatory test can clear. Model "
        "selection used cross-validation F1 on the training data, with Recall as "
        "the supporting criterion — deliberately <i>not</i> test-set scores, which "
        "would optimistically bias the choice."))
    s.append(h2("6.3 &nbsp; Results"))
    s.append(styled_table(
        [["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
         ["Dummy (baseline)", "0.568", "0.000", "0.000", "0.000", "0.500"],
         ["Logistic Regression", "0.751", "0.707", "0.724", "0.715", "0.822"],
         ["KNN", "0.726", "0.681", "0.689", "0.685", "0.797"],
         ["Decision Tree ★", "0.746", "0.681", "0.773", "0.724", "0.807"],
         ["Random Forest", "0.747", "0.695", "0.740", "0.717", "0.826"],
         ["Gradient Boosting", "0.746", "0.711", "0.697", "0.704", "0.823"]],
        [CONTENT_W * 0.3] + [CONTENT_W * 0.14] * 5, highlight_row=4))
    s.append(p("Table 5: Test-set results (1,266 records). ★ = selected model, chosen "
               "by cross-validation F1 (0.732) on training data before the test set "
               "was evaluated.", "caption"))
    s.append(p(
        "Every real model beats the Dummy baseline by a wide margin, confirming "
        "that the legitimate features carry genuine signal. The ensembles achieve "
        "the best ROC-AUC (Random Forest 0.826, Gradient Boosting 0.823), meaning "
        "their probability rankings are slightly stronger. The Decision Tree, "
        "however, has the best F1 and by far the best Recall (0.773): it detects "
        "more positive cases than any competitor, at the cost of more false alarms. "
        "Given the screening argument above and its cross-validation F1, the "
        "Decision Tree was selected and saved as the project pipeline. Selecting "
        "Random Forest instead because of its test ROC-AUC would have meant tuning "
        "the choice on the test set — exactly the practice this project avoids."))
    s.append(h2("6.4 &nbsp; Confusion matrix of the selected model"))
    s.append(styled_table(
        [["", "Predicted 0 (No CKD)", "Predicted 1 (CKD)"],
         ["Actual 0 (No CKD)", "521 — true negatives", "198 — false positives"],
         ["Actual 1 (CKD)", "124 — false negatives", "423 — true positives"]],
        [CONTENT_W * 0.3, CONTENT_W * 0.35, CONTENT_W * 0.35]))
    s.append(p("Table 6: Decision Tree confusion matrix on the test set.", "caption"))
    s.append(p(
        "Of 547 positive test records, the model detects 423 and misses 124 "
        "(Recall 77.3%). Of 719 negative records, 198 are incorrectly flagged "
        "(Precision 68.1%). In a screening workflow those 198 people would receive "
        "a confirmatory laboratory test and be cleared; the 124 missed cases are "
        "the serious error, and they are why Recall — not Accuracy — is the metric "
        "this report emphasises. No threshold tuning was performed to inflate these "
        "numbers; the default 0.5 probability threshold is used throughout."))
    s += figure(CHARTS2 / "roc_curves.png",
                "Figure 7: ROC curves for all compared models. The ensembles rank "
                "probabilities slightly better; the Decision Tree operates at a "
                "higher-recall point.", 0.82)
    s += figure(CHARTS2 / "confusion_matrices.png",
                "Figure 8: Confusion matrices for all compared models on the same "
                "test set.", 0.94)
    s.append(h2("6.5 &nbsp; BUN ablation"))
    s.append(p(
        "Blood urea nitrogen was excluded from the primary model because its "
        "measurement timing and relationship to the stage derivation are "
        "undocumented. To quantify what that caution costs, the identical Decision "
        "Tree was retrained with BUN added, on the same split:"))
    s.append(styled_table(
        [["Configuration", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
         ["Without BUN (primary)", "0.746", "0.681", "0.773", "0.724", "0.807"],
         ["With BUN", "0.740", "0.669", "0.788", "0.724", "0.807"]],
        [CONTENT_W * 0.3] + [CONTENT_W * 0.14] * 5, highlight_row=1))
    s.append(p("Table 7: BUN ablation. F1 is unchanged; Recall rises slightly.", "caption"))
    s.append(p(
        "Adding BUN leaves F1 and ROC-AUC unchanged and trades a little Precision "
        "for a little Recall. The ablation shows the exclusion costs almost nothing "
        "— and it does <b>not</b> prove BUN is a safe predictor, which is why the "
        "primary model remains BUN-free."))
    s.append(h2("6.6 &nbsp; Feature importance"))
    s += figure(CHARTS2 / "permutation_importance.png",
                "Figure 9: Permutation importance for the selected Decision Tree "
                "(drop in test F1 when a column is shuffled). Importance is not "
                "causation.", 0.84)
    s.append(p(
        "Permutation importance measures how much test F1 falls when a column's "
        "values are shuffled, breaking its relationship with the target. It "
        "identifies which inputs the model relies on; it does not prove that a "
        "column is safe, causal, correctly timed, or free of leakage. Those "
        "judgements come from the column definitions in Section 5, not from "
        "importance scores."))
    return s


def app_story():
    s = []
    s += h1("7 &nbsp; Interactive Web Application")
    s.append(p(
        "The general project requirements ask for a complete, dynamic, interactive "
        "data-analysis web application that works on different datasets without "
        "source-code changes. The project delivers this as a Streamlit application "
        "with a dark-mode interface, organised into the required sections. A "
        "general mode accepts any uploaded CSV or Excel file with no CKD-specific "
        "assumptions; a CKD demonstration mode loads the cleaned CKD dataset and the "
        "saved pipeline, with leakage columns never selectable."))
    s.append(styled_table(
        [["Page", "What it does"],
         ["Dashboard", "Dataset overview: dimensions, column types, missingness, "
          "duplicates, and target balance at a glance."],
         ["Data Explorer", "Upload CSV/Excel; inspect columns, types, first/last "
          "records, and descriptive statistics."],
         ["Data Cleaning", "Detect and optionally handle missing values, duplicates, "
          "inconsistent categories, type problems, and IQR/Z-score outliers — each "
          "action previewed before it is applied, with Reset to the original data."],
         ["EDA", "Descriptive statistics, frequency distributions, group-by "
          "aggregation, correlations, and univariate/bivariate analysis."],
         ["Visualisation", "User-selected columns and chart types (histogram, bar, "
          "box, scatter, line, count, correlation heatmap), optional log scale, "
          "and labelled, dark-theme Plotly charts."],
         ["Preprocessing", "Fixed leakage-safe CKD settings; for uploaded datasets, "
          "choose target/features, imputation, one-hot encoding, standard, "
          "min–max or no scaling, split, and random state."],
         ["Machine Learning", "Train and compare Dummy, "
          "Logistic Regression, KNN, Decision Tree, Random Forest, Gradient Boosting, "
          "and a Soft Voting ensemble; best model selected by cross-validation F1; "
          "full metrics and confusion matrix shown."],
         ["Prediction", "CKD manual single-record input and batch upload; "
          "session-model batch upload; returns class with model probability."],
         ["Export", "Download the cleaned dataset (CSV/Excel), analysis and "
          "evaluation results, charts, and the trained model."]],
        [CONTENT_W * 0.26, CONTENT_W * 0.74], align_center_from=99))
    s.append(p("Table 8: Application sections mapped to the general requirements.", "caption"))
    s.append(h2("7.1 &nbsp; Prediction integration"))
    s.append(p(
        "Prediction is integrated in both required forms. In CKD mode, a user can "
        "type one person's values into the single-record form or upload a batch "
        "file; a model trained in the current session supports batch prediction. "
        "Results include the class-1 probability. CKD batch prediction ignores "
        "prohibited leakage columns with a warning and sends only the 13 approved "
        "feature columns through the saved "
        "pipeline, so the imputation, encoding, and scaling fitted during training "
        "are applied identically to new data. Probabilities are labelled as model "
        "probabilities, never as medical certainty, and the interface states that "
        "the output is a screening aid, not a diagnosis."))
    s.append(h2("7.2 &nbsp; Interface"))
    s += figure(SHOTS / "app_dashboard_dark.png",
                "Figure 10: Application Dashboard (dark mode) with the CKD example loaded: 6,326 rows, 29 columns, target balance, and missingness.",
                0.96)
    s += figure(SHOTS / "app_explorer_dark.png",
                "Figure 11: Data Explorer — load the CKD example, the UCI Adult test set, or upload any CSV/Excel file.", 0.96)
    s.append(p(
        "The layout was also reviewed at narrow (mobile) width to confirm that "
        "navigation, tables, and charts remain usable. Code quality follows the "
        "requirements: logic lives in a reusable <font face='Courier'>app_utils.py</font> "
        "module, each page is a separate module under <font face='Courier'>app_pages/</font>, "
        "preprocessing/training/evaluation are reproducible (fixed random states), "
        "and invalid inputs produce explicit error messages rather than silent "
        "failures. An automated test suite of 30 tests covers the core helpers, "
        "cleaning, preprocessing, model comparison, and prediction paths."))
    return s


def new_dataset_story():
    s = []
    s += h1("8 &nbsp; Testing on a New Dataset")
    s.append(p(
        "A general-purpose claim needs evidence. The application was therefore "
        "tested end-to-end on a real dataset that played no part in development: "
        "the UCI Adult census dataset — 48,842 rows × 15 columns, mixed numeric and "
        "categorical fields, a binary <font face='Courier'>income</font> target "
        "(<font face='Courier'>&lt;=50K</font> / <font face='Courier'>&gt;50K</font>), "
        "licensed CC BY 4.0 (DOI 10.24432/C5XW20). The prepared file combines the "
        "UCI training and test files with headers added, labels normalised, and "
        "<font face='Courier'>?</font> values converted to missing. It was not used "
        "to adjust the CKD model in any way."))
    s.append(p(
        "Before cleaning, the Adult data contained 52 complete duplicate rows and "
        "substantial missingness — 2,799 missing <font face='Courier'>workclass</font>, "
        "2,809 missing <font face='Courier'>occupation</font>, and 857 missing "
        "<font face='Courier'>native-country</font> values — exactly the kind of "
        "imperfection the Cleaning page exists to surface. The full workflow was "
        "exercised: upload in Data Explorer, missingness and duplicates in "
        "Dashboard/Cleaning, EDA summaries, visualisation, model training with "
        "<font face='Courier'>income</font> as target, batch prediction, and export."))
    s.append(p(
        "A 5,000-row application-level run (4,000 training / 1,000 test, "
        "<font face='Courier'>random_state=42</font>) produced:"))
    s.append(styled_table(
        [["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
         ["Dummy", "0.756", "0.000", "0.000", "0.000", "0.500"],
         ["Logistic Regression", "0.855", "0.762", "0.590", "0.665", "0.905"],
         ["KNN", "0.820", "0.642", "0.594", "0.617", "0.861"],
         ["Decision Tree", "0.787", "0.556", "0.627", "0.590", "0.733"],
         ["Random Forest", "0.836", "0.692", "0.590", "0.637", "0.894"],
         ["Gradient Boosting", "0.860", "0.799", "0.570", "0.665", "0.914"]],
        [CONTENT_W * 0.3] + [CONTENT_W * 0.14] * 5))
    s.append(p("Table 9: UCI Adult application-functionality test. This validates the "
               "application workflow; it is not a UCI benchmark and not a CKD model "
               "validation.", "caption"))
    s.append(p(
        "The sensible ordering of results — ensembles and logistic regression ahead "
        "of a single tree, all far ahead of the baseline — confirms that target "
        "suggestion, feature handling, preprocessing, training, evaluation, and "
        "prediction all operate correctly on unseen, out-of-domain data with no code "
        "changes."))
    return s


def closing_story():
    s = []
    s += h1("9 &nbsp; Limitations")
    s.append(numbered([
        "<b>Undocumented label derivation.</b> How <font face='Courier'>ckd_stage</font> "
        "was constructed in the source file is unavailable, so the target's clinical "
        "validity cannot be independently confirmed. All results concern reproducing "
        "that label.",
        "<b>Unknown-stage removal.</b> Excluding 46.99% of records was necessary for "
        "label integrity, but it may bias the analysed sample relative to the "
        "original survey population.",
        "<b>No survey weights.</b> NHANES sampling weights were not applied, so no "
        "figure in this report is a population-representative estimate or a "
        "prevalence claim.",
        "<b>Association, not causation or diagnosis.</b> Correlations, importance "
        "scores, and predictions describe statistical patterns in one dataset. The "
        "model is a screening-style aid at best and requires confirmatory laboratory "
        "testing and clinical judgement.",
        "<b>Deliberately withheld signal.</b> Excluding direct renal measurements "
        "removes leakage but also removes the strongest legitimate clinical "
        "predictors, capping achievable performance.",
        "<b>Single-tree variance.</b> Decision Trees can change structure with small "
        "data changes, and their probabilities are coarse. The ensembles' stronger "
        "ROC-AUC suggests a probability-ranking use case might prefer them.",
        "<b>Generality test scope.</b> The UCI Adult exercise validates application "
        "functionality, not CKD performance on external clinical cohorts, which "
        "remains untested.",
    ]))
    s += h1("10 &nbsp; Conclusion and Future Work")
    s.append(p(
        "This project set out to reproduce a binary CKD dataset label from "
        "legitimate features only, and to package the full data-mining workflow — "
        "understanding, cleaning, exploration, visualisation, preprocessing, "
        "modelling with ensembles, evaluation, prediction, and export — into an "
        "interactive application that works on any dataset. Both goals were met. "
        "After removing 5,607 unknown-stage records whose labels could not be "
        "trusted, 6,326 records were analysed; leakage columns were excluded by "
        "construction; six classifiers were compared through identical pipelines; "
        "and the cross-validation-selected Decision Tree detected 423 of 547 "
        "positive test records (Recall 77.3%, Accuracy 74.6%, F1 72.4%, ROC-AUC "
        "0.807), with 198 false positives that a confirmatory test would clear. The "
        "application then reproduced the entire workflow, unchanged, on the "
        "48,842-row UCI Adult dataset."))
    s.append(p(
        "The most valuable future work is not a bigger model but better ground "
        "truth: obtaining the original stage derivation, applying NHANES survey "
        "weights, verifying measurement timing, and validating on an external "
        "clinical cohort with qualified medical review. On the modelling side, "
        "probability calibration and explicit threshold analysis (trading Precision "
        "against Recall for a stated screening policy) would make the output more "
        "actionable, and the Soft Voting ensemble already in the application is a "
        "natural candidate if ranking quality becomes the priority."))
    s += h1("References")
    refs = [
        "National Health and Nutrition Examination Survey (NHANES), 2021–2023. "
        "Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/",
        "CDC NHANES 2021–2023 Diabetes questionnaire (DIQ_L). "
        "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm",
        "CDC NHANES 2021–2023 Smoking questionnaire (SMQ_L). "
        "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm",
        "CDC NHANES 2021–2023 Demographic variables (DEMO_L). "
        "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm",
        "Becker, B. & Kohavi, R. Adult dataset. UCI Machine Learning Repository. "
        "https://archive.ics.uci.edu/dataset/2/adult — DOI: 10.24432/C5XW20 (CC BY 4.0).",
        "Pedregosa, F. et al. Scikit-learn: Machine Learning in Python. Journal of "
        "Machine Learning Research, 12, 2825–2830 (2011). "
        "https://scikit-learn.org/stable/",
        "pandas development team. pandas documentation. https://pandas.pydata.org/docs/",
        "Streamlit documentation. https://docs.streamlit.io/",
        "Plotly Python documentation. https://plotly.com/python/",
        "openpyxl documentation. https://openpyxl.readthedocs.io/",
    ]
    for i, r in enumerate(refs, 1):
        s.append(p(f"[{i}] &nbsp; {r}", "ref"))
    return s


def appendix_story():
    s = []
    s += h1("Appendix A &nbsp; Run Instructions")
    code = [
        "# Run from the project root folder (the folder containing main.py):",
        "cd CKD_Prediction_Project",
        "python -m pip install -r requirements.txt",
        "python main.py                  # Stage 1: cleaning and EDA",
        "python stage2_modeling.py       # Stage 2: modelling and evaluation",
        "streamlit run streamlit_app.py  # Interactive application",
        "python -m unittest discover -s tests -v",
    ]
    box = Table([[p("<br/>".join(c.replace(" ", "&nbsp;") for c in code), "code")]],
                colWidths=[CONTENT_W - 14], hAlign="CENTER")
    box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
    ]))
    s += [box, Spacer(1, 8)]
    s.append(p(
        "Source code, the original dataset, this report, and the presentation are "
        "also published in the project repository: "
        "https://github.com/Ziyad-000/ckd-data-mining-project"))
    s += h1("Appendix B &nbsp; Project File Structure")
    s.append(styled_table(
        [["Path", "Contents"],
         ["main.py", "Stage 1 — cleaning, audits, EDA charts and report"],
         ["stage2_modeling.py", "Stage 2 — preprocessing, model comparison, ablation"],
         ["streamlit_app.py", "Application entry point"],
         ["app_pages/", "Dashboard, Explorer, Cleaning, EDA, Visualisation, "
          "Preprocessing, Machine Learning, Prediction, Export pages"],
         ["app_utils.py", "Reusable data, preprocessing, modelling, and chart helpers"],
         ["data/", "Original NHANES-derived source CSV (unmodified)"],
         ["outputs/", "Stage 1 and Stage 2 outputs, charts, and saved pipeline"],
         ["test_datasets/", "UCI Adult external test data and its documentation"],
         ["tests/", "Automated test suite (30 tests)"],
         ["report/", "This report (Markdown source, PDF generator, PDF)"],
         ["presentation/", "Project presentation and defense questions"]],
        [CONTENT_W * 0.3, CONTENT_W * 0.7], align_center_from=99))
    s += h1("Appendix C &nbsp; Anticipated Defense Questions")
    qa = [
        ("Why were 5,607 records removed?",
         "Their CKD stage was Unknown yet they were labelled positive. Keeping them "
         "would train the model on missing-data patterns, not disease patterns."),
        ("Why is Recall emphasised over Accuracy?",
         "Missing a positive case is costlier than a false alarm that a confirmatory "
         "test clears, so the share of positives detected is the metric that matters."),
        ("Why was Random Forest not selected despite higher ROC-AUC?",
         "Selection used cross-validation F1 on training data. Choosing by test-set "
         "ROC-AUC would tune the decision on the test set and bias the estimate."),
        ("Why exclude eGFR and albumin–creatinine ratio if they predict so well?",
         "Because a CKD stage is derived from them; using them is target leakage and "
         "the resulting score would be meaningless."),
        ("Why can BUN not be presented as safe?",
         "Its measurement timing and relationship to the stage derivation are "
         "undocumented. The ablation shows excluding it costs almost nothing."),
        ("Why is this not a medical diagnosis?",
         "The stage derivation is undocumented, the data were not clinically "
         "validated, and Recall is 77.3% — a screening aid, not a diagnosis."),
        ("Does the application really work on other datasets?",
         "Yes — it was exercised end-to-end on UCI Adult (48,842 × 15) with no code "
         "changes, from upload through training, prediction, and export."),
    ]
    for q, a in qa:
        s.append(p(f"<b>{q}</b><br/>{a}", "body_left"))
    return s


def build() -> None:
    doc = ReportDoc(
        str(OUTPUT), pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=20 * mm, bottomMargin=18 * mm,
        title="CKD Classification and Interactive Data Mining Application — Final Report",
        author="Ziyad Sayed, Ahmed Abbas Hussein Ahmed, Omar Ahmed Abdelaziz Ali, "
               "Mohamed Hussein Elsayed Omar",
        subject="Data Mining final project: CKD dataset classification and a "
                "general-purpose Streamlit analysis application",
        keywords="data mining, CKD, NHANES, classification, Streamlit, leakage",
    )
    cover_frame = Frame(MARGIN, 18 * mm, CONTENT_W, PAGE_H - 36 * mm,
                        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    body_frame = Frame(MARGIN, 18 * mm, CONTENT_W, PAGE_H - 38 * mm,
                       leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[cover_frame], onPage=draw_cover),
        PageTemplate(id="body", frames=[body_frame], onPage=draw_body),
    ])
    story = (cover_story() + toc_story() + front_story() + dataset_story()
             + cleaning_story() + eda_story() + preprocessing_story()
             + modeling_story() + app_story() + new_dataset_story()
             + closing_story() + appendix_story())
    doc.multiBuild(story)
    print(OUTPUT)


if __name__ == "__main__":
    build()
