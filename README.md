# Chronic Kidney Disease Prediction — Data Mining Project

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white)
![Pandas](https://img.shields.io/badge/pandas-Data-150458?logo=pandas&logoColor=white)

A complete data-mining workflow for binary chronic kidney disease (CKD) label
prediction on NHANES 2021–2023 records — data cleaning, exploratory analysis,
leakage-safe preprocessing, model comparison with ensemble methods, and a
general-purpose interactive **Streamlit** application that runs the same
workflow on any uploaded dataset without code changes.

> **Scope statement.** This project predicts the *dataset label* (`ckd_present`).
> The derivation of `ckd_stage` in the source file is undocumented and the
> model has not been clinically validated. It is a screening-style analysis
> exercise, **not a medical diagnosis tool**.

---

## Key results

The source file contained 11,933 rows, of which 5,607 (47.0%) had
`ckd_stage = Unknown` yet were labelled positive. Those records were removed
before any modelling, leaving **6,326 known-stage records**
(3,592 No CKD / 2,734 CKD, 43.2% positive).

Models were compared on an 80/20 stratified split (5,060 train / 1,266 test)
and the winner was selected by **cross-validation F1 on the training data** —
never by test performance. The selected model is a **Decision Tree**
(`max_depth = 4`):

| Metric | Decision Tree (test set) |
|---|---:|
| Accuracy | **74.6%** |
| Precision | **68.1%** |
| Recall | **77.3%** (423 of 547 positive records detected) |
| F1-score | **72.4%** |
| ROC-AUC | **0.807** |
| Confusion matrix | TN 521 · FP 198 · FN 124 · TP 423 |

Recall is emphasised deliberately: in a screening setting, missing a positive
case costs more than a false alarm that a confirmatory test can clear.

### Model comparison (test set)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | CV F1 |
|---|---:|---:|---:|---:|---:|---:|
| Dummy (majority baseline) | 0.568 | 0.000 | 0.000 | 0.000 | 0.500 | 0.000 |
| Logistic Regression | 0.751 | 0.707 | 0.724 | 0.715 | 0.822 | 0.724 |
| KNN | 0.726 | 0.681 | 0.689 | 0.685 | 0.797 | 0.686 |
| **Decision Tree (selected)** | **0.746** | **0.681** | **0.773** | **0.724** | **0.807** | **0.732** |
| Random Forest | 0.747 | 0.695 | 0.740 | 0.717 | 0.826 | 0.722 |
| Gradient Boosting | 0.746 | 0.711 | 0.697 | 0.704 | 0.823 | 0.719 |

The Dummy baseline predicts "No CKD" for everyone: it scores 56.8% accuracy
while detecting zero positive cases — a reminder that accuracy alone is
misleading on imbalanced screening problems. The interactive app additionally
offers a **Soft Voting** ensemble (averaged class probabilities) alongside the
models above, using the same cross-validation selection rule.

---

## Dataset

- **Source:** NHANES 2021–2023 records (`data/CKD_NHANES_2021_2023.csv`),
  11,933 rows × 29 columns as received.
- **Target:** `ckd_present` — `0` for `No CKD`, `1` for stages 1–5, after
  removing unknown-stage records (6,326 rows analysed).
- **Features used (13):** `age`, `poverty_income_ratio`, `bmi`,
  `bp_systolic`, `bp_diastolic`, `gender`, `ethnicity`, `education_level`,
  `diabetes_diagnosed`, `insulin_use`, `diabetes_pills`, `ever_smoked`,
  `current_smoker`.

### Leakage control

Columns that define or directly derive the label are excluded from training
by construction and are never selectable in the app:

`participant_id`, `ckd_stage`, `ckd_present`, `egfr`, `serum_creatinine`,
`albumin_creatinine_ratio`, `urine_albumin`, `urine_creatinine`,
`blood_urea_nitrogen`

Withholding this diagnostic signal caps achievable performance — by design.
A model that "predicts" CKD from eGFR would only be re-deriving its own label.

---

## Pipeline

1. **Data understanding** — dimensions, column types, descriptive statistics,
   target/stage distributions, missingness audit.
2. **Cleaning** — unknown-stage records removed; NHANES refusal codes
   (`7` = refused, `9` = don't know) converted to missing with counts logged;
   structural missing (skip patterns, e.g. insulin questions only asked when
   relevant) distinguished from ordinary missing — a blank is never assumed
   to mean "No"; duplicates and value ranges checked; outliers flagged with
   IQR for inspection, not deleted.
3. **EDA & visualisation** — distributions, target-wise comparisons,
   correlation heatmap, skewness (log1p view for heavily skewed labs),
   missingness charts. Correlation is treated as association, never causation.
4. **Preprocessing** — median imputation for numeric columns; categorical
   and structural missing values kept as an explicit `Unknown / not
   applicable` category; one-hot encoding (no invented ordering for nominal
   categories); standard scaling only for Logistic Regression, KNN, and
   Soft Voting — all inside an sklearn `Pipeline` / `ColumnTransformer`, so
   preprocessing is learned from training data only and applied identically
   to test and prediction inputs.
5. **Modelling** — Dummy baseline, Logistic Regression, KNN, Decision Tree,
   Random Forest, Gradient Boosting (ensembles), plus Soft Voting in the app;
   stratified split, cross-validation for selection and tuning.
6. **Evaluation** — Accuracy, Precision, Recall, F1, ROC-AUC and confusion
   matrices for every model; selection by CV F1, test set reserved for final
   reporting.
7. **Prediction & export** — manual single-record input or batch file upload
   with predicted label and probability; cleaned data, results and the
   trained pipeline are downloadable.

### Generality check

The application was verified end-to-end on an unrelated real dataset —
**UCI Adult** (48,842 × 15) — from upload through cleaning, EDA,
visualisation, training, prediction and export, with no code changes. This
validates application generality; it is not a UCI benchmark or a CKD
validation. The Adult files and their documentation are in `test_datasets/`;
the application loads `adult.csv` directly.

---

## The application

A dark-mode Streamlit app with nine pages. In CKD mode the target and the 13
approved features are fixed and leakage columns are locked out; for uploaded
datasets the app detects numeric/categorical columns, suggests a binary
target and sensible default features.

| Page | What it does |
|---|---|
| Dashboard | Dataset overview: rows, columns, missing values, target balance |
| Data Explorer | Upload CSV/Excel; inspect columns, types, head/tail, statistics |
| Data Cleaning | Choose and apply cleaning operations with before/after feedback |
| EDA | Distributions, correlations, group-by summaries, patterns |
| Visualization | Interactive Plotly charts: histogram, bar, box, scatter, line, count, and correlation heatmap, with an optional log scale for highly skewed values |
| Preprocessing | Fixed leakage-safe CKD settings; for uploaded datasets, target/feature, imputation, encoding, scaling, split, and random-state choices |
| Machine Learning | Train & compare seven models including Soft Voting; CV/test metrics, ROC curves, confusion matrix, best model by CV F1 |
| Prediction | CKD single-record form and batch upload; session-model batch upload; label + probability |
| Export | Download cleaned dataset (CSV/Excel), results and trained model |

---

## Getting started

Run from the project root (the folder containing `main.py`):

```bash
python -m pip install -r requirements.txt

python main.py                  # Stage 1: cleaning + EDA
python stage2_modeling.py       # Stage 2: modelling + evaluation
streamlit run streamlit_app.py  # Interactive application

python -m unittest discover -s tests -v   # 30 tests
```

Paths are resolved relative to each script, so the working directory does
not matter. Charts are saved to disk; no windows are opened.

**Requirements:** Python 3.11+, pandas, NumPy, scikit-learn, Streamlit,
Plotly, Matplotlib, Seaborn, openpyxl, joblib, ReportLab
(see `requirements.txt`).

---

## Project structure

```text
CKD_Prediction_Project/
├── main.py                  # Stage 1 — cleaning, EDA, charts, phase report
├── stage2_modeling.py       # Stage 2 — training, CV selection, evaluation
├── streamlit_app.py         # Application entry point
├── app_utils.py             # Core logic: cleaning, preprocessing, models, charts
├── app_pages/               # Dashboard, Explorer, Cleaning, EDA, Visualization,
│                            #   Preprocessing, Machine Learning, Prediction, Export
├── data/                    # Original NHANES CSV as received
├── outputs/                 # Stage outputs, charts, metrics, saved pipeline
├── test_datasets/           # UCI Adult generality test (+ documentation)
├── tests/                   # 30 unit tests
├── report/                  # Final report (Markdown source + generated PDF)
└── presentation/            # Animated PPTX, static PDF, generator, defense questions
```

---

## Limitations

1. The derivation of `ckd_stage` is undocumented — target validity is not
   independently confirmed, and results must not be presented as diagnosis.
2. Removing 47.0% unknown-stage records may bias the analysed sample.
3. No NHANES survey weights are applied — nothing here is a
   population-representative prevalence estimate.
4. Association, not causation; confirmatory testing and clinical judgement
   would be required for any real use.
5. Withheld diagnostic signal (eGFR, ACR, creatinine…) caps performance by
   design; ensembles rank cases better (higher ROC-AUC) even though the
   single tree won on CV F1.
6. No external clinical-cohort validation has been performed.

**Future work:** obtain the stage derivation, apply survey weights, verify
measurement timing, validate externally with clinical review, add probability
calibration and threshold analysis.

---

## Team

Faculty of Computers and Information, Assiut University

- Ziyad Sayed Abdel-Tawab Mohamed
- Ahmed Abbas Hussein Ahmed
- Omar Ahmed Abdelaziz Ali
- Mohamed Hussein Elsayed Omar

## References

1. NHANES 2021–2023, CDC. <https://wwwn.cdc.gov/nchs/nhanes/>
2. CDC NHANES DIQ_L. <https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm>
3. CDC NHANES SMQ_L. <https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm>
4. CDC NHANES DEMO_L. <https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm>
5. Becker & Kohavi, Adult dataset, UCI ML Repository.
   <https://archive.ics.uci.edu/dataset/2/adult> — DOI 10.24432/C5XW20 (CC BY 4.0)
6. Pedregosa et al., Scikit-learn, JMLR 12 (2011). <https://scikit-learn.org/stable/>
7. pandas documentation. <https://pandas.pydata.org/docs/>
8. Streamlit documentation. <https://docs.streamlit.io/>
9. Plotly Python documentation. <https://plotly.com/python/>
10. openpyxl documentation. <https://openpyxl.readthedocs.io/>
