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
Hard Voting takes the class predicted by each model. Soft Voting averages probability estimates. No voting ensemble was implemented in this project.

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
