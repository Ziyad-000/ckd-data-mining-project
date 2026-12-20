from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape, inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation"
OUT.mkdir(parents=True, exist_ok=True)

NAVY = "10243E"
BLUE = "235789"
TEAL = "19A7A0"
ORANGE = "F4A261"
WHITE = "FFFFFF"
OFFWHITE = "F4F7FA"
DARK = "1F2937"
GREEN = "3A7D44"
RED = "C44536"


def rgb(value):
    value = value.strip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def set_bg(slide, color=NAVY):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color)


def add_text(slide, text, x, y, w, h, size=24, color=WHITE, bold=False,
             align=PP_ALIGN.LEFT, font="Aptos"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = frame.paragraphs[0]
    p.text = text
    p.alignment = align
    run = p.runs[0]
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    return box


def add_kicker(slide, text):
    add_text(slide, text.upper(), 0.6, 0.30, 4.8, 0.28, 11, ORANGE, True)


def add_footer(slide, number):
    add_text(slide, f"{number:02d}", 11.85, 7.05, 0.55, 0.25, 10, "A9B4C2", True, PP_ALIGN.RIGHT)


def add_notes(slide, text):
    try:
        notes = slide.notes_slide.notes_text_frame
        notes.text = text
    except Exception:
        pass


def add_metric(slide, x, y, w, value, label, accent=TEAL):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(1.18))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(OFFWHITE)
    shape.line.color.rgb = rgb(accent)
    shape.line.width = Pt(2)
    add_text(slide, value, x + 0.12, y + 0.12, w - 0.24, 0.45, 28, DARK, True)
    add_text(slide, label, x + 0.12, y + 0.66, w - 0.24, 0.34, 12, DARK, False)


prs = Presentation()
prs.slide_width = Inches(13.333333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

# 1
slide = prs.slides.add_slide(blank)
set_bg(slide)
add_kicker(slide, "Data Mining Project")
add_text(slide, "From data to a\nCKD dataset classifier", 0.75, 1.25, 8.4, 1.55, 38, WHITE, True)
add_text(slide, "A general Streamlit app + an auditable CKD demo", 0.75, 3.10, 8.2, 0.55, 20, "CFE2F3")
shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.55), Inches(1.55), Inches(2.6), Inches(3.65))
shape.fill.solid()
shape.fill.fore_color.rgb = rgb(BLUE)
shape.line.fill.background()
add_text(slide, "11,933", 9.75, 2.05, 2.2, 0.55, 32, WHITE, True, PP_ALIGN.CENTER)
add_text(slide, "source rows", 9.75, 2.62, 2.2, 0.35, 14, "D8E8F5", False, PP_ALIGN.CENTER)
add_text(slide, "6,326", 9.75, 3.42, 2.2, 0.55, 32, WHITE, True, PP_ALIGN.CENTER)
add_text(slide, "known-stage rows", 9.75, 4.00, 2.2, 0.35, 14, "D8E8F5", False, PP_ALIGN.CENTER)
add_footer(slide, 1)
add_notes(slide, "قول: مشروعنا اتقسم لمعالجة البيانات، Modelling، وتطبيق تقدر تدخله داتا عامة. الهدف مش تشخيص طبي، بل التنبؤ بتصنيف موجود في الداتا. الرابط للسلايد الجاية: هنشوف الداتا أصلًا.")

# 2
slide = prs.slides.add_slide(blank)
set_bg(slide, OFFWHITE)
add_kicker(slide, "Story")
add_text(slide, "One story. One rule.", 0.75, 0.75, 7.4, 0.62, 34, DARK, True)
add_text(slide, "The app must work beyond CKD", 0.75, 1.55, 5.8, 0.42, 20, BLUE, True)
add_text(slide, "No CKD assumptions in general mode", 0.75, 2.05, 5.8, 0.42, 20, DARK)
add_text(slide, "CKD kept as a documented demo", 0.75, 2.55, 5.8, 0.42, 20, DARK)
add_text(slide, "No direct renal features as predictors", 0.75, 3.05, 5.8, 0.42, 20, DARK)
add_text(slide, "We test reality before claiming success", 0.75, 3.55, 5.8, 0.42, 20, DARK)
shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.25), Inches(1.30), Inches(5.1), Inches(4.65))
shape.fill.solid()
shape.fill.fore_color.rgb = rgb(BLUE)
shape.line.fill.background()
add_text(slide, "DATA → CLEAN → EXPLORE\n→ PIPELINE → MODELS\n→ PREDICT → EXPORT", 7.65, 2.05, 4.3, 2.85, 22, WHITE, True, PP_ALIGN.CENTER)
add_footer(slide, 2)
add_notes(slide, "قول: الغرض الأساسي هو إثبات إن المنطق العام قابل للنقل لداتا غير CKD، مع فصل إعدادات المثال الجاهز. الرابط للسلايد الجاية: نبدأ بمصدر الداتا الحقيقي.")

# 3
slide = prs.slides.add_slide(blank)
set_bg(slide)
add_kicker(slide, "Dataset")
add_text(slide, "NHANES 2021–2023", 0.75, 0.82, 7.2, 0.72, 34, WHITE, True)
add_text(slide, "29 columns • mixed survey and laboratory fields", 0.75, 1.60, 8.2, 0.42, 18, "CFE2F3")
add_metric(slide, 0.75, 2.45, 3.0, "11,933", "original rows", ORANGE)
add_metric(slide, 4.05, 2.45, 3.0, "29", "original columns", TEAL)
add_metric(slide, 7.35, 2.45, 3.0, "0", "complete duplicate rows", GREEN)
add_text(slide, "Operational label", 0.75, 5.10, 3.2, 0.35, 16, ORANGE, True)
add_text(slide, "No CKD → 0    |    Stage 1–5 → 1", 0.75, 5.52, 7.2, 0.48, 24, WHITE, True)
add_footer(slide, 3)
add_notes(slide, "قول: الداتا مصدرها NHANES وهي ليست داتا حضورية متوازنة للسكان. المؤشر هنا هو تصنيف تشغيلي، مش تشخيص طبي. ننتقل لصفوف Unknown.")

# 4
slide = prs.slides.add_slide(blank)
set_bg(slide, OFFWHITE)
add_kicker(slide, "Target decision")
add_text(slide, "Unknown is not a disease label", 0.75, 0.82, 9.5, 0.72, 34, DARK, True)
add_metric(slide, 0.75, 2.05, 3.45, "5,607", "Unknown rows removed", RED)
add_metric(slide, 4.45, 2.05, 3.45, "46.99%", "of original rows", ORANGE)
add_metric(slide, 8.15, 2.05, 3.45, "6,326", "known-stage rows", GREEN)
add_text(slide, "3,592  /  56.78%", 0.75, 4.45, 4.5, 0.45, 22, DARK, True)
add_text(slide, "No CKD", 0.75, 4.95, 4.5, 0.34, 14, GREEN, True)
add_text(slide, "2,734  /  43.22%", 7.15, 4.45, 4.5, 0.45, 22, DARK, True)
add_text(slide, "CKD label", 7.15, 4.95, 4.5, 0.34, 14, BLUE, True)
add_text(slide, "Limitation: these percentages describe the cleaned sample, not population prevalence.", 0.75, 6.15, 11.2, 0.45, 16, RED, True)
add_footer(slide, 4)
add_notes(slide, "قول: لا تعاملنا Unknown كأنه مرض. كنا عايزين نعرّف العينة المعروفة، لأن سبب المرحلة المجهولة غير موثق. الرابط للسلايد الجاية: إزاي نظفنا الـmissing والتكرار.")

# 5
slide = prs.slides.add_slide(blank)
set_bg(slide)
add_kicker(slide, "Cleaning")
add_text(slide, "Missing values have meanings", 0.75, 0.82, 9.2, 0.72, 34, WHITE, True)
add_text(slide, "114,393", 0.75, 2.10, 3.0, 0.62, 30, ORANGE, True)
add_text(slide, "missing cells in source", 0.75, 2.76, 3.2, 0.36, 14, "CFE2F3")
add_text(slide, "17,686", 4.20, 2.10, 3.0, 0.62, 30, ORANGE, True)
add_text(slide, "remaining in cleaned file", 4.20, 2.76, 3.2, 0.36, 14, "CFE2F3")
add_text(slide, "Not applicable", 7.65, 2.10, 2.2, 0.40, 18, WHITE, True)
add_text(slide, "True missing", 7.65, 2.95, 2.2, 0.40, 18, WHITE, True)
add_text(slide, "Eligibility unknown", 7.65, 3.80, 2.6, 0.40, 18, WHITE, True)
add_text(slide, "No outlier deletion", 7.65, 4.65, 2.8, 0.40, 18, ORANGE, True)
add_footer(slide, 5)
add_notes(slide, "قول: 7 و9 اتفسرت من كوديبوك NHANES واتحولت إلى missing، لكن نمط السؤال اتفصل: لا ينطبق، missing حقيقي، وأهلية غير معروفة. القيم المتطرفة متترفضش تلقائيًا.")

# 6
slide = prs.slides.add_slide(blank)
set_bg(slide, OFFWHITE)
add_kicker(slide, "EDA")
add_text(slide, "Age and mean/median tell different parts", 0.75, 0.82, 10.5, 0.72, 34, DARK, True)
picture = OUT.parent / "outputs" / "stage1_qa_followup" / "charts" / "target_distribution.png"
if picture.exists():
    slide.shapes.add_picture(str(picture), Inches(0.75), Inches(1.80), width=Inches(4.1), height=Inches(4.2))
add_metric(slide, 5.25, 1.80, 3.35, "61.38 / 65", "CKD age mean / median", BLUE)
add_metric(slide, 8.85, 1.80, 3.35, "38.92 / 37", "No-CKD age mean / median", GREEN)
add_metric(slide, 5.25, 3.35, 3.35, "66.95 / 11.59", "CKD urine albumin mean / median", ORANGE)
add_metric(slide, 8.85, 3.35, 3.35, "11.45 / 8.45", "No-CKD urine albumin mean / median", TEAL)
add_text(slide, "Correlation is association, not causation.", 5.25, 5.25, 7.0, 0.42, 16, RED, True)
add_footer(slide, 6)
add_notes(slide, "قول: عرضنا المتوسط والوسيط معًا لأن Urine albumin متلتوي. الفرق الوصفي لا يثبت سببية ولا يبرر إدخال القياس في الموديل.")

# 7
slide = prs.slides.add_slide(blank)
set_bg(slide)
add_kicker(slide, "Data leakage")
add_text(slide, "Safety first: remove direct stage inputs", 0.75, 0.82, 10.5, 0.72, 34, WHITE, True)
add_text(slide, "Forbidden", 0.75, 1.80, 2.5, 0.40, 18, ORANGE, True)
add_text(slide, "participant_id • ckd_stage • ckd_present\neGFR • serum creatinine • ACR\nurine albumin • urine creatinine\nBUN in the primary model", 0.75, 2.25, 5.2, 3.20, 19, WHITE)
add_text(slide, "Why", 7.15, 1.80, 2.5, 0.40, 18, ORANGE, True)
add_text(slide, "The column can describe or derive the answer.\nIt can leak by meaning—not only by feature importance.", 7.15, 2.25, 5.0, 2.40, 20, WHITE)
add_text(slide, "Primary model: 13 allowed features", 7.15, 5.15, 4.8, 0.48, 18, TEAL, True)
add_footer(slide, 7)
add_notes(slide, "قول: Feature importance لا يثبت الأمان. منعنا كل عمود مرتبط بالمرحلة أو بديفنيشنه، بما فيها ACR ومكونات البول. الرابط للسلايد الجاية: البنية الملتزمة بالتقسيم وPipeline.")

# 8
slide = prs.slides.add_slide(blank)
set_bg(slide, OFFWHITE)
add_kicker(slide, "Preprocessing")
add_text(slide, "Everything learned inside the Pipeline", 0.75, 0.82, 10.5, 0.72, 34, DARK, True)
add_metric(slide, 0.75, 1.95, 3.45, "80 / 20", "train / test", BLUE)
add_metric(slide, 4.45, 1.95, 3.45, "42", "random state", TEAL)
add_metric(slide, 8.15, 1.95, 3.45, "5-fold", "stratified CV", ORANGE)
add_text(slide, "Median", 0.75, 4.10, 2.4, 0.40, 18, BLUE, True)
add_text(slide, "numeric missing", 0.75, 4.55, 3.0, 0.34, 14, DARK)
add_text(slide, "Unknown + OHE", 4.45, 4.10, 2.8, 0.40, 18, BLUE, True)
add_text(slide, "categorical missing", 4.45, 4.55, 3.0, 0.34, 14, DARK)
add_text(slide, "Scaling only for LR/KNN", 8.15, 4.10, 3.5, 0.40, 18, BLUE, True)
add_text(slide, "Trees use no scaling", 8.15, 4.55, 3.0, 0.34, 14, DARK)
add_text(slide, "No SMOTE — 43.22% / 56.78% is not severely imbalanced.", 0.75, 6.10, 11.2, 0.42, 16, RED, True)
add_footer(slide, 8)
add_notes(slide, "قول: Random State 42 بيكرر التقسيمة ولا يعني رقم سحري. Stratify يحافظ نسب الفئات. التعويض والترميز والتقييس يتعلموا من Training فقط.")

# 9
slide = prs.slides.add_slide(blank)
set_bg(slide)
add_kicker(slide, "Model comparison")
add_text(slide, "F1 and Recall beat Accuracy alone", 0.75, 0.82, 10.5, 0.72, 34, WHITE, True)
metrics = [
    ("Dummy", "0.568", "0.500"),
    ("Logistic", "0.751", "0.822"),
    ("KNN", "0.726", "0.797"),
    ("Decision Tree", "0.746", "0.807"),
    ("Random Forest", "0.747", "0.826"),
    ("Gradient Boosting", "0.746", "0.823"),
]
for i, (name, acc, auc) in enumerate(metrics):
    y = 1.75 + i * 0.72
    add_text(slide, name, 0.75, y, 3.2, 0.35, 15, WHITE, i == 3)
    add_text(slide, f"Accuracy {acc}", 4.25, y, 2.5, 0.35, 15, "CFE2F3")
    add_text(slide, f"ROC-AUC {auc}", 7.25, y, 2.5, 0.35, 15, "CFE2F3")
add_text(slide, "Random Forest: highest test AUC, but lower CV F1 than Decision Tree.", 0.75, 6.35, 11.4, 0.42, 16, ORANGE, True)
add_footer(slide, 9)
add_notes(slide, "قول: كل الموديلات اتقيمت على نفس Test. Hard وSoft Voting ما اتنفذوش؛ RF وGradient Boosting ensembles منفردين. اختيارنا يحترم CV F1 مش أعلى AUC في الاختبار.")

# 10
slide = prs.slides.add_slide(blank)
set_bg(slide, OFFWHITE)
add_kicker(slide, "Final choice")
add_text(slide, "Decision Tree wins the stated criterion", 0.75, 0.82, 10.8, 0.72, 34, DARK, True)
add_metric(slide, 0.75, 2.00, 2.65, "74.6%", "Accuracy", BLUE)
add_metric(slide, 3.65, 2.00, 2.65, "68.1%", "Precision", ORANGE)
add_metric(slide, 6.55, 2.00, 2.65, "77.3%", "Recall", TEAL)
add_metric(slide, 9.45, 2.00, 2.65, "72.4%", "F1", GREEN)
add_text(slide, "ROC-AUC 80.7%", 0.75, 4.25, 4.5, 0.52, 24, DARK, True)
add_text(slide, "423 detected • 124 missed • 198 false alarms", 0.75, 5.05, 9.7, 0.62, 22, RED, True)
add_text(slide, "Why not Random Forest?", 9.45, 4.25, 2.7, 0.40, 16, BLUE, True)
add_text(slide, "The selection was based on CV F1; test AUC was not tuned.", 9.45, 4.75, 2.8, 1.20, 14, DARK)
add_footer(slide, 10)
add_notes(slide, "قول: النتيجة تكتشف 423 من 547، تفوت 124، وتنذر 198. ده trade-off واضح، مش معناه تشخيص. Random Forest أعلى AUC لكن القرارات اتعملت على CV F1 موثوق.")

# 11
slide = prs.slides.add_slide(blank)
set_bg(slide)
add_kicker(slide, "Confusion matrix")
add_text(slide, "The missed cases are visible", 0.75, 0.82, 10.2, 0.72, 34, WHITE, True)
picture = OUT.parent / "outputs" / "stage2" / "charts" / "confusion_matrices.png"
if picture.exists():
    slide.shapes.add_picture(str(picture), Inches(0.75), Inches(1.45), width=Inches(7.4), height=Inches(5.25))
add_text(slide, "124", 8.55, 2.15, 2.8, 0.55, 34, ORANGE, True)
add_text(slide, "false negatives", 8.55, 2.74, 2.8, 0.35, 14, "CFE2F3")
add_text(slide, "198", 8.55, 3.75, 2.8, 0.55, 34, RED, True)
add_text(slide, "false positives", 8.55, 4.34, 2.8, 0.35, 14, "CFE2F3")
add_footer(slide, 11)
add_notes(slide, "قول: مصفوفة الالتباس مبينة الأرقام للستة نماذج. للموديل النهائي، 124 مريض اتفوّت و198 تنبيه زيادة. ده يوضّح ليه Recall مهم لكن لازم نناقش Precision.")

# 12
slide = prs.slides.add_slide(blank)
set_bg(slide, OFFWHITE)
add_kicker(slide, "Streamlit application")
add_text(slide, "One interface, two modes", 0.75, 0.82, 10.2, 0.72, 34, DARK, True)
picture = OUT / "screenshots" / "desktop_final.png"
if picture.exists():
    slide.shapes.add_picture(str(picture), Inches(0.75), Inches(1.55), width=Inches(7.2), height=Inches(4.55))
add_text(slide, "General mode", 8.55, 1.55, 3.2, 0.40, 18, BLUE, True)
add_text(slide, "CSV / Excel\nCleaning\nEDA & charts\nTrain & export", 8.55, 2.10, 3.2, 2.10, 17, DARK)
add_text(slide, "CKD demo", 8.55, 4.55, 3.2, 0.40, 18, ORANGE, True)
add_text(slide, "13 allowed inputs\nSaved Pipeline\nbatch / person", 8.55, 5.10, 3.2, 1.20, 17, DARK)
add_footer(slide, 12)
add_notes(slide, "قول: وضع عام لا يعتمد CKD، ووضع demo يستخدم الـPipeline المحفوظ و13 عمود مسموح فقط. ننتقل لتجربة الداتا الجديدة.")

# 13
slide = prs.slides.add_slide(blank)
set_bg(slide)
add_kicker(slide, "Generalization test")
add_text(slide, "UCI Adult: a real, different dataset", 0.75, 0.82, 10.8, 0.72, 34, WHITE, True)
add_metric(slide, 0.75, 2.05, 3.25, "48,842", "rows", BLUE)
add_metric(slide, 4.25, 2.05, 3.25, "15", "columns", TEAL)
add_metric(slide, 7.75, 2.05, 3.25, "52", "duplicate rows", ORANGE)
add_text(slide, "Mixed numeric + categorical fields", 0.75, 4.30, 5.0, 0.42, 18, WHITE, True)
add_text(slide, "Binary target: income", 0.75, 4.82, 5.0, 0.42, 18, WHITE, True)
add_text(slide, "5,000-row app test: 4,000 train / 1,000 test", 0.75, 5.34, 8.0, 0.42, 18, ORANGE, True)
add_text(slide, "Source: UCI Adult • CC BY 4.0 • DOI 10.24432/C5XW20", 0.75, 6.10, 11.2, 0.40, 14, "CFE2F3")
add_footer(slide, 13)
add_notes(slide, "قول: Adult عشان تثبت إن التطبيق عام. الأرقام دي لا تتغير موديل CKD ولا تعتبر نتيجة المشروع الأساسية. نعرض الحدود والخاتمة.")

# 14
slide = prs.slides.add_slide(blank)
set_bg(slide, OFFWHITE)
add_kicker(slide, "Limitations & conclusion")
add_text(slide, "Honest output, clear boundaries", 0.75, 0.82, 10.8, 0.72, 34, DARK, True)
add_text(slide, "What we can defend", 0.75, 1.85, 4.2, 0.40, 18, BLUE, True)
add_text(slide, "• Reproducible cleaning and split\n• No prohibited-model inputs\n• Pipeline-level preprocessing\n• Real app and Adult test", 0.75, 2.35, 5.1, 2.50, 18, DARK)
add_text(slide, "What we cannot claim", 7.15, 1.85, 4.2, 0.40, 18, RED, True)
add_text(slide, "• Medical diagnosis\n• Population prevalence\n• Documented stage derivation\n• External clinical validation", 7.15, 2.35, 5.0, 2.50, 18, DARK)
add_text(slide, "Next", 7.15, 5.30, 2.0, 0.35, 16, ORANGE, True)
add_text(slide, "Clinical verification • weights • external cohort", 7.15, 5.70, 5.0, 0.55, 16, DARK, True)
add_footer(slide, 14)
add_notes(slide, "قول: الخلاصة هي نظام تكرار وتحليل، لا منتج تشخيصي. لو المعيد سأل عن Data Leakage أو Voting أو Recall، النقطة الأساسية هي المعنى والتوقيت وقابلية الدفاع.")

pptx_path = OUT / "CKD_Data_Mining_Presentation.pptx"
prs.save(pptx_path)

# PDF matching the 14-slide deck
pdf_path = OUT / "CKD_Data_Mining_Presentation.pdf"
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="SlideTitle", parent=styles["Heading1"], fontName="Helvetica-Bold",
                         fontSize=24, leading=28, textColor=HexColor("#10243E")))
styles.add(ParagraphStyle(name="SlideBody", parent=styles["BodyText"], fontName="Helvetica",
                         fontSize=16, leading=20, textColor=HexColor("#1F2937")))

def pdf_slide(title, bullets):
    story.append(Paragraph(title, styles["SlideTitle"]))
    story.append(Spacer(1, 0.25 * inch))
    for bullet in bullets:
        story.append(Paragraph("• " + bullet, styles["SlideBody"]))
        story.append(Spacer(1, 0.12 * inch))

story = []
for index, title, bullets in [
    (1, "From data to a CKD dataset classifier", ["11,933 source rows", "6,326 known-stage rows", "Dataset classification, not medical diagnosis"]),
    (2, "One story. One rule.", ["The app works beyond CKD", "CKD is a documented demo", "No direct renal features as predictors"]),
    (3, "NHANES 2021–2023", ["29 columns", "3,592 No CKD; 2,734 CKD label", "Operational rule: No CKD=0; Stage 1–5=1"]),
    (4, "Unknown is not a disease label", ["5,607 Unknown rows removed", "46.99% of source rows", "Cleaned-sample percentages, not population prevalence"]),
    (5, "Missing values have meanings", ["114,393 source missing cells", "17,686 cleaned missing cells", "Not applicable / true missing / eligibility unknown"]),
    (6, "Age and mean/median tell different parts", ["CKD age mean/median: 61.38 / 65", "No-CKD: 38.92 / 37", "Correlation does not imply causation"]),
    (7, "Safety first: remove direct stage inputs", ["eGFR, creatinine, ACR, urine components excluded", "BUN excluded from the primary model", "13 allowed features"]),
    (8, "Everything learned inside the Pipeline", ["80/20 Stratified Split", "random_state=42", "Median / Unknown + OHE / scaling where needed"]),
    (9, "F1 and Recall beat Accuracy alone", ["Dummy 0.568 Accuracy", "Random Forest test AUC 0.826", "Decision Tree selected by CV F1"]),
    (10, "Decision Tree wins the stated criterion", ["Accuracy 74.6%", "Precision 68.1%; Recall 77.3%; F1 72.4%", "423 detected; 124 missed; 198 false alarms"]),
    (11, "The missed cases are visible", ["Confusion matrix for all compared models", "124 false negatives", "198 false positives"]),
    (12, "One interface, two modes", ["General CSV/Excel analysis", "CKD saved-Pipeline demo", "13 approved prediction features"]),
    (13, "UCI Adult: a real, different dataset", ["48,842 rows; 15 columns", "52 duplicate rows", "Only an application-generalization test"]),
    (14, "Honest output, clear boundaries", ["Reproducible cleaning and modeling", "No medical diagnosis claim", "Next: clinical verification, weights, external cohort"]),
]:
    if index > 1:
        story.append(PageBreak())
    pdf_slide(title, bullets)

pdf = SimpleDocTemplate(
    str(pdf_path),
    pagesize=landscape((13.333333 * inch, 7.5 * inch)),
    rightMargin=0.55 * inch,
    leftMargin=0.55 * inch,
    topMargin=0.55 * inch,
    bottomMargin=0.55 * inch,
)
pdf.build(story)

print(pptx_path)
print(pdf_path)
