# Viva / Presentation Questions

## 1. What is the data-leakage risk?
Any column directly used to derive or describe the target can leak by meaning. We excluded stage, target, identifiers, eGFR, creatinine, urine albumin, urine creatinine, ACR, and BUN from the primary model.

## 2. Why was `Unknown` removed?
The stage is not reliable enough for a known-state classification label. Removing it avoids treating an unknown case as CKD, but creates selection bias and prevents population-prevalence claims.

## 3. Why `random_state=42`?
It makes the train/test split reproducible. It is a fixed seed, not a guarantee of model quality.

## 4. What does Stratified Split do?
It preserves the class proportions in training and test sets so both parts remain close to 43.22% CKD and 56.78% No CKD.

## 5. Hard Voting vs Soft Voting
Hard Voting takes the class predicted by each model and uses the majority. Soft Voting averages the models' probability estimates, so confident models count more. The application implements Soft Voting as the seventh compared model; the saved Phase 2 result remains the cross-validation-selected Decision Tree.

## 6. Why is Recall important?
Missing a real positive CKD label can be more harmful than generating an additional false alert. Recall measures how many actual positives are detected.

## 7. Why Precision is still important
High Recall alone can create many false alerts. Precision asks how many predicted positives are actually positive.

## 8. Why not select the highest test ROC-AUC?
Test ROC-AUC should not be used to tune or select a model. We used cross-validation F1 and Recall for selection, and test data for final comparison.

## 9. What does BUN ablation show?
Adding BUN raised Recall from 77.3% to 78.8% while F1 stayed 72.4%, but the difference does not prove safe or independent data.

## 10. What does the model claim medically?
Nothing final. It predicts a dataset label derived from the project’s CKD-stage categorization, not an independently verified diagnosis.

## 11. Why was the Decision Tree selected if Random Forest has higher test ROC-AUC?
Selection was fixed in advance as cross-validation F1 on the training data, with Recall as tie-breaker. The Decision Tree had the best CV F1 (0.732). Using the test set to switch to Random Forest afterwards would leak the evaluation into model selection.

## 12. What is structural missingness, and does log scale fix it?
Some questions only apply to a subgroup, for example insulin questions for people with diabetes. A blank there can mean "not applicable", not "No" and not a lost measurement. It is kept as an explicit Unknown / not-applicable category. Log scale is different: it only compresses a highly skewed numeric distribution for display and does not fix missing answers.

## 13. Why do age and ethnicity dominate the model?
Permutation importance shows the saved tree relies mainly on age, then ethnicity. Age is a genuine risk factor known before diagnosis. Ethnicity splits are dataset-specific associations, not a general medical rule, and may not generalise to other populations.

## 14. Why is the result not close to 98%?
Because the diagnostic columns that define the label were deliberately withheld. A near-perfect score would suggest leakage. Accuracy 74.6% with Recall 77.3% is the honest result from the 13 allowed features.

## 15. What does the UCI Adult test prove?
It proves the application workflow generalises to a different real dataset without code changes. It does not validate the CKD model medically or benchmark it against other CKD studies.
