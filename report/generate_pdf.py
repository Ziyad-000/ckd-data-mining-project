from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "report" / "Final_Report.pdf"


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CenterTitle", parent=styles["Title"], alignment=TA_CENTER))
styles.add(ParagraphStyle(name="Section", parent=styles["Heading1"], textColor=colors.HexColor("#235789")))
styles.add(ParagraphStyle(name="BodySmall", parent=styles["BodyText"], fontSize=9, leading=12))


def section(title: str) -> Paragraph:
    return Paragraph(title, styles["Section"])


def paragraph(text: str) -> Paragraph:
    return Paragraph(text, styles["BodyText"])


def model_table() -> Table:
    data = [
        ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
        ["Dummy", "0.568", "0.000", "0.000", "0.000", "0.500"],
        ["Logistic Regression", "0.751", "0.707", "0.724", "0.715", "0.822"],
        ["KNN", "0.726", "0.681", "0.689", "0.685", "0.797"],
        ["Decision Tree", "0.746", "0.681", "0.773", "0.724", "0.807"],
        ["Random Forest", "0.747", "0.695", "0.740", "0.717", "0.826"],
        ["Gradient Boosting", "0.746", "0.711", "0.697", "0.704", "0.823"],
    ]
    table = Table(data, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#235789")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ]
        )
    )
    return table


def build() -> None:
    document = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
        title="CKD Data Mining Project",
    )
    story = []

    story.extend(
        [
            Spacer(1, 1.8 * inch),
            Paragraph("Chronic Kidney Disease Dataset Classification and Interactive Data Mining Application", styles["CenterTitle"]),
            Spacer(1, 0.25 * inch),
            Paragraph("Course: Data Mining", styles["BodyText"]),
            Paragraph("Faculty: Faculty of Computers and Information", styles["BodyText"]),
            Paragraph("University: Assiut University", styles["BodyText"]),
            Paragraph(
                "Team members: Ziyad Sayed Abdel Tawab Mohamed; Ahmed Abbas Hussein Ahmed; "
                "Omar Ahmed Abdelaziz Ali; Mohamed Hussein Elsayed Omar",
                styles["BodyText"],
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            section("Abstract"),
            paragraph(
                "This project cleans and explores NHANES 2021–2023 records, applies leakage-controlled preprocessing, "
                "compares six classifiers, and provides a Streamlit application. The source contained 11,933 rows and "
                "29 columns. After removing 5,607 Unknown-stage records, 6,326 rows remained. The 80/20 stratified "
                "split produced 5,060 training rows and 1,266 test rows. The selected Decision Tree achieved Accuracy "
                "0.746, Precision 0.681, Recall 0.773, F1 0.724, and ROC-AUC 0.807."
            ),
            section("1. Dataset and Operational Target"),
            paragraph(
                "The operational label is 0 for No CKD and 1 for Stage 1 through Stage 5. Unknown-stage rows were excluded. "
                "The original derivation of ckd_stage is undocumented, so this is a dataset label classification rather "
                "than a confirmed medical diagnosis."
            ),
            paragraph(
                "The cleaned sample contains 3,592 label-0 rows (56.78%) and 2,734 label-1 rows (43.22%). "
                "These proportions describe the cleaned sample after removing Unknown records and are not population prevalence."
            ),
            section("2. Cleaning and EDA"),
            paragraph(
                "No complete duplicate rows or duplicate participant identifiers remained. Source missing cells were "
                "114,393; after cleaning, the Stage 1 cleaned dataset reported 17,686 missing cells. IQR outliers were "
                "reported but not deleted automatically."
            ),
            paragraph(
                "Selected mean and median comparisons: age 38.92/61.38 mean and 37/65 median, BMI 28.58/29.73 mean "
                "and 27.10/28.60 median, BUN 12.77/17.15 mean and 12/16 median, and urine albumin 11.45/66.95 mean "
                "and 8.45/11.59 median. Urine albumin is strongly right-skewed."
            ),
            section("3. Leakage and Preprocessing"),
            paragraph(
                "The Pipeline excludes participant_id, ckd_stage, ckd_present, eGFR, serum creatinine, albumin-creatinine "
                "ratio, urine albumin, and urine creatinine. BUN is excluded from the primary model. Numeric imputation "
                "uses the median, categorical missing values use Unknown, and One-Hot Encoding handles unknown categories."
            ),
            section("4. Machine Learning Results"),
            model_table(),
            Spacer(1, 0.15 * inch),
            paragraph(
                "The Decision Tree was selected using cross-validation F1, not test-set ROC-AUC. It obtained 521 true "
                "negatives, 198 false positives, 124 false negatives, and 423 true positives."
            ),
        ]
    )

    for title, image in [
        ("Figure 1: ROC Curves", ROOT / "outputs" / "stage2" / "charts" / "roc_curves.png"),
        ("Figure 2: Confusion Matrices", ROOT / "outputs" / "stage2" / "charts" / "confusion_matrices.png"),
        ("Figure 3: Permutation Importance", ROOT / "outputs" / "stage2" / "charts" / "permutation_importance.png"),
    ]:
        if image.exists():
            story.extend([PageBreak(), section(title), Image(str(image), width=6.8 * inch, height=4.1 * inch)])

    for title, image, width, height in [
        ("Figure 4: Desktop Interface Review", ROOT / "report" / "screenshots" / "desktop_final.png", 6.8, 4.25),
        ("Figure 5: Narrow-Width Interface Review", ROOT / "report" / "screenshots" / "dashboard_mobile_final.png", 3.2, 6.93),
    ]:
        if image.exists():
            story.extend([PageBreak(), section(title), Image(str(image), width=width * inch, height=height * inch)])

    story.extend(
        [
            PageBreak(),
            section("5. BUN Ablation"),
            paragraph(
                "With BUN removed, Decision Tree test Accuracy was 0.746, Precision 0.681, Recall 0.773, F1 0.724, "
                "and ROC-AUC 0.807. With BUN added, Accuracy was 0.740, Precision 0.669, Recall 0.788, F1 0.724, "
                "and ROC-AUC 0.807. The F1 difference was negligible, and the ablation does not establish safety."
            ),
            section("6. Streamlit Application"),
            paragraph(
                "The application uses a dark-mode interface and has Dashboard, Data Explorer, Data Cleaning, EDA, Visualization, Preprocessing, "
                "Machine Learning, Prediction, and Export pages. The Machine Learning page compares Dummy, Logistic Regression, KNN, Decision Tree, Random Forest, Gradient Boosting, and a Soft Voting ensemble, selecting by cross-validation F1. General mode accepts any uploaded CSV or Excel file "
                "without CKD-specific assumptions. CKD Demo mode uses only the saved Pipeline feature columns."
            ),
            section("7. New-Dataset Test"),
            paragraph(
                "The UCI Adult dataset was used to test application generality. It has 48,842 rows and 15 columns, "
                "a binary income target, mixed field types, missing values, and 52 complete duplicate rows. Source: "
                "https://archive.ics.uci.edu/dataset/2/adult, DOI 10.24432/C5XW20, licensed CC BY 4.0."
            ),
            section("8. Limitations"),
            paragraph(
                "The stage derivation is undocumented; Unknown-stage removal may introduce bias; NHANES sampling weights "
                "were not applied; results are not population-representative; and the model is not a clinical diagnosis "
                "tool. Decision Tree probability and performance require careful external validation."
            ),
            section("9. Conclusion"),
            paragraph(
                "The project implements a reproducible academic workflow and a general-purpose interface. Future work "
                "should obtain the stage derivation, evaluate external cohorts, verify data timing, and conduct qualified "
                "clinical review."
            ),
            section("References"),
            paragraph(
                "NHANES 2021–2023: https://wwwn.cdc.gov/nchs/nhanes/; UCI Adult: "
                "https://archive.ics.uci.edu/dataset/2/adult; Streamlit: https://docs.streamlit.io/; "
                "pandas: https://pandas.pydata.org/docs/; scikit-learn: https://scikit-learn.org/stable/."
            ),
        ]
    )

    document.build(story)


if __name__ == "__main__":
    build()
    print(OUTPUT)
