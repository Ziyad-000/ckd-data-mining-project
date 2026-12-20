# UCI Adult Dataset Test Record

- Dataset name: Adult
- Source: UCI Machine Learning Repository
- Dataset page: https://archive.ics.uci.edu/dataset/2/adult
- Dataset DOI: https://doi.org/10.24432/C5XW20
- Data files used: https://archive.ics.uci.edu/ml/machine-learning-databases/adult/adult.data and https://archive.ics.uci.edu/ml/machine-learning-databases/adult/adult.test
- License: Creative Commons Attribution 4.0 International (CC BY 4.0)
- Access date: 2026-12-19
- Size: 48,842 rows and 15 columns after removing the test-file header line
- Target: `income`, with `<=50K` and `>50K`
- Domain: U.S. census/social data, different from CKD
- Missing markers: `?` and whitespace variants; 2,799 missing `workclass`, 2,809 missing `occupation`, and 857 missing `native_country`
- Duplicate rows: 52 complete duplicate rows

The dataset was downloaded from UCI because it is a documented real-world binary-classification dataset with mixed numeric and categorical fields. It was not used to tune or change the CKD model.

## Prepared test procedure

1. Combine the UCI training and test files.
2. Restore the 15 column headers.
3. Remove the test-file header row.
4. Normalize trailing periods in income labels.
5. Convert `?` markers to missing values.
6. Save the resulting file as `test_datasets/adult.csv`.
7. Load it through the application Data Explorer.
8. Check Dashboard counts, missing values, and duplicates.
9. Apply duplicate removal and missing-value actions in Data Cleaning.
10. Run EDA and visualization.
11. Choose `income` as target and train the session models.
12. Export cleaned data and model metrics.

The application should report 48,842 rows and 15 columns before cleaning. These figures are descriptive of this test dataset and are not CKD results.

## Observed application behavior

A 5,000-row direct application-model test trained 4,000 rows and tested 1,000 rows. Logistic Regression selected F1 0.665 and Gradient Boosting matched F1 0.665 with higher Accuracy 0.860 and ROC-AUC 0.914. No CKD tuning settings were used, and these results are not CKD benchmark figures.
