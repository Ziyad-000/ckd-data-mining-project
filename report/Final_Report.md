# Chronic Kidney Disease Dataset Classification and Interactive Data Mining Application

**Course:** Data Mining

**Faculty:** Faculty of Computers and Information

**University:** Assiut University

**Team members:**

1. Ziyad Sayed Abdel Tawab Mohamed
2. Ahmed Abbas Hussein Ahmed
3. Omar Ahmed Abdelaziz Ali
4. Mohamed Hussein Elsayed Omar


## Abstract

This project applies data cleaning, exploratory data analysis, preprocessing, and binary classification to NHANES 2021–2023 records for an operational CKD dataset label. The original source contained 11,933 rows and 29 columns. Records with an `Unknown` CKD stage were removed, leaving 6,326 rows. Under the approved operational rule, `ckd_present` is 0 for `No CKD` and 1 for stages 1 through 5. The documented stage derivation is unavailable, so this label is not validated as a medical diagnosis. An 80/20 stratified split produced 5,060 training rows and 1,266 test rows. A saved Decision Tree Pipeline was selected from cross-validation F1 and achieved test Accuracy 0.746, Precision 0.681, Recall 0.773, F1 0.724, and ROC-AUC 0.807. The project also includes a Streamlit application for general-purpose dataset analysis and a CKD demonstration, and was tested with the real UCI Adult dataset.

## 1. Introduction

The project investigates whether routine demographic, survey, and laboratory fields can reproduce a binary dataset label for CKD status. Chronic kidney disease is a medical condition that normally requires clinical validation, timing, laboratory interpretation, and medical context. The application therefore distinguishes the operational dataset label from a confirmed medical diagnosis.

The main goals are to:

1. clean and describe the NHANES-derived dataset;
2. prevent target and diagnostic-feature leakage;
3. compare classification models using reproducible preprocessing;
4. provide an interactive general-purpose analysis application;
5. demonstrate the application on a real dataset outside the CKD domain.

## 2. Dataset

### 2.1 CKD source data

The project source file is `data/CKD_NHANES_2021_2023.csv`. It has 11,933 rows and 29 columns. The original file was not changed during cleaning.

The operational target is not inferred from laboratory thresholds in this project. It follows the existing stage label:

- `ckd_stage = "No CKD"` means `ckd_present = 0`;
- `ckd_stage = "Stage 1"` through `"Stage 5"` means `ckd_present = 1`;
- `ckd_stage = "Unknown"` is removed before analysis.

The source derivation of `ckd_stage` is not documented in the project files. Therefore, `ckd_present` represents a dataset classification rule, not an independently verified medical diagnosis.

### 2.2 Cleaning result

There were 5,607 rows with `Unknown` stage, representing 46.99% of the original 11,933 rows. They were removed for the known-stage analysis. The remaining 6,326 rows contain:

- 3,592 rows labeled 0, or 56.78%;
- 2,734 rows labeled 1, or 43.22%.

This split distribution describes the cleaned sample after removing Unknown records. It must not be interpreted as population prevalence.

The cleaned dataset retains 29 columns. No complete duplicate rows or duplicate `participant_id` values remained. Source missing cells were 114,393; after the cleaning and refusal-code updates, the Stage 1 cleaned dataset reported 17,686 missing cells.

Special response codes 7 and 9 were converted to missing values where the NHANES code meaning supported that interpretation. For example:

- `diabetes_diagnosed`: 4 values of 9;
- `diabetes_pills`: 7 values of 9;
- `ever_smoked`: 7 values of 7 and 7 values of 9;
- `education_level`: 11 values of 9.

Structural missing values were kept distinct from actual missing responses. “Not applicable” and “eligibility unknown” were not silently changed to median or mean values.

### 2.3 Key variable meanings

- Age: respondent age in years.
- BMI: Body Mass Index, calculated from height and weight.
- BUN: Blood Urea Nitrogen, a blood measurement that is not used in the primary CKD Pipeline.
- eGFR: estimated glomerular filtration rate; a renal function measurement and a prohibited input.
- Serum creatinine: creatinine in blood; prohibited input.
- Albumin-creatinine ratio: urine albumin divided by urine creatinine; prohibited input.
- Urine albumin and urine creatinine: components related to the urine albumin-creatinine ratio; prohibited inputs.

## 3. Exploratory Data Analysis

### 3.1 Target and stage distributions

The cleaned dataset contained 3,592 No CKD records and 2,734 records from Stage 1 to Stage 5. Stage 2 was the largest CKD stage label with 1,875 rows.

### 3.2 Selected numerical comparisons

| Variable | Target 0 mean | Target 1 mean | Target 0 median | Target 1 median |
|---|---:|---:|---:|---:|
| Age | 38.92 | 61.38 | 37.00 | 65.00 |
| BMI | 28.58 | 29.73 | 27.10 | 28.60 |
| BUN | 12.77 | 17.15 | 12.00 | 16.00 |
| Urine albumin | 11.45 | 66.95 | 8.45 | 11.59 |

The mean urine-albumin difference is strongly affected by a right-skewed tail. The median remains much lower, so both measures are reported. The project did not remove outliers solely because IQR identified them.

![Target distribution](../outputs/stage1_qa_followup/charts/target_distribution.png)

*Figure 1: CKD target distribution after removing Unknown records.*

![Age distribution](../outputs/stage1_qa_followup/charts/age_distribution.png)

*Figure 2: Age distribution.*

![BMI distribution](../outputs/stage1_qa_followup/charts/bmi_distribution.png)

*Figure 3: BMI distribution.*

![Urine albumin on log scale](../outputs/stage1_qa_followup/charts/urine_albumin_log1p.png)

*Figure 4: Urine albumin using log1p scale to make the long tail readable.*

![Correlation heatmap](../outputs/stage1_qa_followup/charts/correlation_heatmap.png)

*Figure 5: Numeric correlation heatmap. Correlation does not prove causation.*

The strongest recorded Pearson correlation with target was eGFR (-0.687), followed by age (0.537), BUN (0.377), and serum creatinine (0.343). These variables include direct or closely related stage information and are not all allowed in the primary model.

## 4. Data Cleaning and Leakage Controls

Exact duplicate rows and duplicate participant identifiers were checked. Outliers were identified using IQR but were not deleted automatically. The urine albumin and albumin-creatinine ratio distributions were highly skewed, so log transformations or robust model choices were considered without changing the cleaning data silently.

Training was prohibited from using:

- `participant_id`;
- `ckd_stage`;
- `ckd_present`;
- `egfr`;
- `serum_creatinine`;
- `albumin_creatinine_ratio`;
- `urine_albumin`;
- `urine_creatinine`;
- BUN in the primary Pipeline.

The excluded field list protects the target, participant identity, direct renal diagnostic measurements, and stage components. It is not based on feature importance.

## 5. Preprocessing

The 6,326-row cleaned dataset was split with an 80/20 Stratified Split and `random_state=42`:

- Training: 5,060 rows, 2,873 label 0 and 2,187 label 1;
- Test: 1,266 rows, 719 label 0 and 547 label 1.

Stratification keeps the class proportions similar in both partitions. Random State 42 makes the partition reproducible; it is not a quality parameter.

Numeric missing values were imputed with the median in the training part of each Pipeline. Categorical missing values were represented with `Unknown` and converted with One-Hot Encoding. Standard Scaling was applied to Logistic Regression and KNN. Tree-based models did not require scaling. Education was treated categorically rather than as an inferred ordinal scale.

No SMOTE was used because the cleaned classes were moderately balanced. Grid Search used only the training data and a five-fold Stratified Cross-Validation.

## 6. Machine Learning Models

The following models were evaluated on the same test set:

- Dummy Classifier as a baseline;
- Logistic Regression as a linear classifier;
- KNN as a distance-based classifier;
- Decision Tree as a single interpretable tree;
- Random Forest as a tree ensemble;
- Gradient Boosting as a sequential ensemble.

Accuracy is the proportion of all correct predictions. Precision is the proportion of predicted positives that are actually positive. Recall is the proportion of actual positives detected. F1 is the balance between Precision and Recall. ROC-AUC measures ranking quality across probability thresholds and is not a medical accuracy guarantee.

### 6.1 Results

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Dummy | 0.568 | 0.000 | 0.000 | 0.000 | 0.500 |
| Logistic Regression | 0.751 | 0.707 | 0.724 | 0.715 | 0.822 |
| KNN | 0.726 | 0.681 | 0.689 | 0.685 | 0.797 |
| Decision Tree | 0.746 | 0.681 | 0.773 | 0.724 | 0.807 |
| Random Forest | 0.747 | 0.695 | 0.740 | 0.717 | 0.826 |
| Gradient Boosting | 0.746 | 0.711 | 0.697 | 0.704 | 0.823 |

The Decision Tree was selected because it had the highest cross-validation F1, 0.732, and tied the selection context to Recall. Random Forest had a higher test ROC-AUC of 0.826, but test-set ROC-AUC was not used to select the final model.

### 6.2 Selected model confusion matrix

The Decision Tree test-set Confusion Matrix was:

|  | Predicted 0 | Predicted 1 |
|---|---:|---:|
| Actual 0 | 521 | 198 |
| Actual 1 | 124 | 423 |

It correctly identified 423 of 547 positive labels and missed 124. It also produced 198 false positive predictions. The Recall of 0.773 means about 77.3% of positive labels in the test partition were detected.

![ROC curves](../outputs/stage2/charts/roc_curves.png)

*Figure 6: ROC curves for all compared models.*

![Confusion matrices](../outputs/stage2/charts/confusion_matrices.png)

*Figure 7: Confusion matrices for all compared models.*

### 6.3 BUN ablation

BUN was kept outside the primary model because its timing and relationship to the stage label were not documented. A paired comparison using the same split and Decision Tree settings found:

- Without BUN: Accuracy 0.746, Precision 0.681, Recall 0.773, F1 0.724, ROC-AUC 0.807;
- With BUN: Accuracy 0.740, Precision 0.669, Recall 0.788, F1 0.724, ROC-AUC 0.807.

BUN increased Recall while keeping F1 nearly unchanged. This does not prove that BUN is a safe or independent predictor.

### 6.4 Permutation importance

![Permutation importance](../outputs/stage2/charts/permutation_importance.png)

*Figure 8: Permutation importance for the selected Decision Tree on test data. Importance is not causation.*

Permutation importance measures test F1 change after shuffling a column. It does not prove column safety, timing, causation, or the absence of leakage.

## 7. Web Application

The Streamlit application separates general data analysis from the CKD demonstration:

- general mode: accepts CSV or Excel files and uses no CKD column assumptions;
- CKD demo: loads the cleaned CKD dataset or uses the saved Pipeline for person-level and batch predictions.

The application uses a dark-mode interface and includes Dashboard, Data Explorer, Data Cleaning, EDA, Visualization, Preprocessing, Machine Learning, Prediction, and Export pages. In the application, the Machine Learning page compares Dummy, Logistic Regression, KNN, Decision Tree, Random Forest, Gradient Boosting, and a Soft Voting ensemble, selecting the best model by cross-validation F1 on the training data rather than test-set F1. Cleaning actions are optional and previewed before application. A Reset action restores the original loaded dataset.

The Prediction page rejects prohibited CKD columns and sends only the 13 saved-model feature columns. Batch predictions include a class-1 probability, explicitly described as a model probability rather than a medical certainty.

![Desktop Data Explorer](screenshots/desktop_final.png)

*Figure: Desktop interface review.*

![Narrow-width overview](screenshots/dashboard_mobile_final.png)

*Figure: Narrow-width interface review.*

## 8. Testing on a New Dataset

### 8.1 Dataset selection

The UCI Adult dataset was selected as a real, documented, out-of-domain test:

- 48,842 rows and 15 columns;
- target: `income`, with `<=50K` and `>50K`;
- domain: census and employment data;
- license: CC BY 4.0;
- source: https://archive.ics.uci.edu/dataset/2/adult;
- DOI: https://doi.org/10.24432/C5XW20;
- access date: 2026-12-19.

The app combined the UCI training and test files, added headers, removed the test-file header, normalized labels, and converted `?` values to missing values. It was not used to adjust the CKD model.

### 8.2 Test observations

Before cleaning, the UCI Adult data contained 48,842 rows, 15 columns, 52 complete duplicate rows, 2,799 missing workclass values, 2,809 missing occupation values, and 857 missing native-country values.

The prepared file is `test_datasets/adult.csv`. The complete test record is `test_datasets/adult_dataset_documentation.md`.

The application should accept the file in Data Explorer, expose missingness and duplicates in Dashboard/Cleaning, calculate EDA summaries, build visualizations, train a session model after selecting `income` as target, predict batch values when the selected feature columns are present, and export cleaned data and metrics.

A 5,000-row application-level test produced:

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Dummy | 0.756 | 0.000 | 0.000 | 0.000 | 0.500 |
| Logistic Regression | 0.855 | 0.762 | 0.590 | 0.665 | 0.905 |
| KNN | 0.820 | 0.642 | 0.594 | 0.617 | 0.861 |
| Decision Tree | 0.787 | 0.556 | 0.627 | 0.590 | 0.733 |
| Random Forest | 0.836 | 0.692 | 0.590 | 0.637 | 0.894 |
| Gradient Boosting | 0.860 | 0.799 | 0.570 | 0.665 | 0.914 |

The 5,000-row run split into 4,000 training rows and 1,000 test rows with `random_state=42`. It is only an application-functionality test, not a full UCI benchmark.

## 9. Limitations

1. The source derivation of `ckd_stage` is unavailable, so CKD target validity is not independently confirmed.
2. Unknown-stage records were removed. This may bias the cleaned sample and the result distribution.
3. NHANES sampling weights were not applied, so estimates are not population-representative.
4. The analysis and model do not establish causation or clinical diagnosis.
5. Direct renal measurements and components of the dataset target were excluded, reducing potential leakage but possibly lowering performance.
6. Decision Trees can be sensitive to small changes and their probabilities require careful interpretation.
7. The Adult test is a generalization test for application functionality, not a CKD model validation.

## 10. Conclusion and Future Work

The project delivered a reproducible cleaning and EDA workflow, a leakage-controlled model comparison, a saved Decision Tree Pipeline, a general-purpose Streamlit application, and a real-dataset usability test. The final model detected 423 of 547 positive test records but also generated 198 false positives.

Future work should obtain the original stage derivation, add NHANES survey weights if available, evaluate external clinical cohorts, verify data timing and outcome construction, and conduct calibration and threshold analysis with qualified clinical review.

## 11. References

1. National Health and Nutrition Examination Survey, 2021–2023: https://wwwn.cdc.gov/nchs/nhanes/
2. CDC NHANES DIQ questionnaire: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm
3. CDC NHANES SMQ questionnaire: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm
4. CDC NHANES DEMO: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm
5. UCI Adult: https://archive.ics.uci.edu/dataset/2/adult
6. UCI Adult DOI: https://doi.org/10.24432/C5XW20
7. Streamlit documentation: https://docs.streamlit.io/
8. pandas documentation: https://pandas.pydata.org/docs/
9. scikit-learn documentation: https://scikit-learn.org/stable/
10. openpyxl documentation: https://openpyxl.readthedocs.io/
11. Plotly documentation: https://plotly.com/python/

## Appendix A. Run Instructions

```powershell
# Run from the project root folder (the folder containing main.py):
cd CKD_Prediction_Project
python -m pip install -r requirements.txt
python main.py
python stage2_modeling.py
streamlit run streamlit_app.py
python -m unittest discover -s tests -v
```

## Appendix B. Project File Structure

- `main.py`: Stage 1 cleaning and EDA;
- `stage2_modeling.py`: Stage 2 modeling;
- `streamlit_app.py`: Streamlit entrypoint;
- `app_pages/`: application pages;
- `app_utils.py`: reusable data and model helpers;
- `outputs/stage1_qa_followup/`: Stage 1 outputs;
- `outputs/stage2/`: Stage 2 outputs;
- `test_datasets/adult.csv`: external application test data;
- `test_datasets/adult_dataset_documentation.md`: external test record;
- `report/Final_Report.md`: editable final report.

## Appendix C. Possible Defense Questions

**What does Recall mean?** It is the proportion of actual positive records detected by the model.

**Why was Random Forest not selected?** It had higher test ROC-AUC, but the selection rule used cross-validation F1 and Recall because test-set tuning can create an optimistic choice.

**Why can BUN not be presented as safe?** Its timing and relationship to the source stage derivation are not documented.

**Why is this not a medical diagnosis?** The original stage construction is undocumented and the dataset was not clinically validated.
