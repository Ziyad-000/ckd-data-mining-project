"""Reproducible, dataset-label-only CKD binary classification (phase 2)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "outputs" / "stage1_qa_followup" / "CKD_Cleaned_Stage1.csv"
OUTPUT_DIR = ROOT / "outputs" / "stage2"
CHART_DIR = OUTPUT_DIR / "charts"
SEED = 42
TEST_SIZE = 0.20
TARGET = "ckd_present"
STAGE = "ckd_stage"

NUMERIC_FEATURES = [
    "age",
    "poverty_income_ratio",
    "bmi",
    "bp_systolic",
    "bp_diastolic",
]
CATEGORICAL_FEATURES = [
    "gender",
    "ethnicity",
    "education_level",
    "diabetes_diagnosed",
    "insulin_use",
    "diabetes_pills",
    "ever_smoked",
    "current_smoker",
]
BASE_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
BUN_FEATURE = "blood_urea_nitrogen"

# Target, identifiers, direct stage inputs, and related renal laboratory
# measurements are never allowed into the primary model's feature matrix.
PROHIBITED_FEATURES = {
    "participant_id",
    "ckd_stage",
    "ckd_present",
    "egfr",
    "serum_creatinine",
    "albumin_creatinine_ratio",
    "urine_albumin",
    "urine_creatinine",
    "phosphorus",
    "bicarbonate",
    "calcium",
    "uric_acid",
    "albumin_serum",
}

MODEL_SPECS = {
    "Dummy": (
        DummyClassifier(strategy="most_frequent"),
        {},
        False,
    ),
    "LogisticRegression": (
        LogisticRegression(
            max_iter=1000, solver="liblinear", random_state=SEED
        ),
        {"classifier__C": [0.25, 1.0]},
        True,
    ),
    "KNN": (
        KNeighborsClassifier(n_jobs=1),
        {"classifier__n_neighbors": [5, 11]},
        True,
    ),
    "DecisionTree": (
        DecisionTreeClassifier(random_state=SEED),
        {"classifier__max_depth": [4, 8]},
        False,
    ),
    "RandomForest": (
        RandomForestClassifier(random_state=SEED, n_jobs=1),
        {"classifier__max_depth": [8, None]},
        False,
    ),
    "GradientBoosting": (
        GradientBoostingClassifier(random_state=SEED, max_depth=2),
        {"classifier__n_estimators": [60, 100]},
        False,
    ),
}


def map_stage_to_target(value: object) -> int | None:
    """Map the approved dataset rule; this does not establish a medical label."""
    if not isinstance(value, str):
        return None
    normalized = value.strip().casefold()
    if normalized == "no ckd":
        return 0
    if re.match(r"^stage\s*[1-5](?:[ab])?(?=\s|\(|$)", normalized):
        return 1
    return None


def validate_target(frame: pd.DataFrame) -> dict:
    if STAGE not in frame or TARGET not in frame:
        raise ValueError(f"Dataset must contain {STAGE!r} and {TARGET!r}.")
    mapped = frame[STAGE].map(map_stage_to_target)
    if mapped.isna().any():
        examples = frame.loc[mapped.isna(), STAGE].astype(str).unique()[:5].tolist()
        raise ValueError(f"Unmapped/Unknown stage values are not allowed: {examples}")
    if not frame[TARGET].isin([0, 1]).all():
        raise ValueError(f"{TARGET} must contain only binary 0/1 values.")
    mismatches = int(mapped.ne(frame[TARGET]).sum())
    if mismatches:
        raise ValueError(
            f"Dataset target does not match the approved stage mapping: {mismatches} rows."
        )
    counts = frame[TARGET].value_counts().sort_index()
    return {
        "rows": int(len(frame)),
        "unknown_or_unmapped_stages": int(mapped.isna().sum()),
        "mapping_mismatches": mismatches,
        "target_counts": {str(int(k)): int(v) for k, v in counts.items()},
        "mapping": "No CKD -> 0; Stage 1 through Stage 5 -> 1; Unknown excluded",
        "interpretation": (
            "Dataset classification only. The original derivation of ckd_stage "
            "is undocumented; this is not a validated medical diagnosis."
        ),
    }


def validate_features(features: list[str]) -> None:
    found = sorted(set(features).intersection(PROHIBITED_FEATURES))
    if found:
        raise ValueError(f"Prohibited target/leakage fields in features: {found}")
    if len(features) != len(set(features)):
        raise ValueError("Duplicate feature columns are not allowed.")


def _categorical_input(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep numeric survey codes categorical and make missing values imputable."""
    result = frame.copy()
    for column in CATEGORICAL_FEATURES:
        result[column] = result[column].map(
            lambda value: str(value) if pd.notna(value) else np.nan
        )
    return result


def _make_preprocessor(
    numeric_features: list[str], categorical_features: list[str], scale_numeric: bool
) -> ColumnTransformer:
    numeric_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        numeric_steps.append(("scaler", StandardScaler()))
    numeric_pipeline = Pipeline(numeric_steps)
    categorical_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="constant", fill_value="Unknown")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        [
            ("numeric", numeric_pipeline, numeric_features),
            ("categorical", categorical_pipeline, categorical_features),
        ],
        sparse_threshold=0.0,
    )


def build_pipeline(
    model_name: str,
    *,
    include_bun: bool = False,
    model_params: dict | None = None,
) -> Pipeline:
    if model_name not in MODEL_SPECS:
        raise ValueError(f"Unknown model: {model_name}")
    numeric = list(NUMERIC_FEATURES)
    if include_bun:
        numeric.append(BUN_FEATURE)
    features = numeric + list(CATEGORICAL_FEATURES)
    validate_features(features)
    estimator, _, scale_numeric = MODEL_SPECS[model_name]
    pipeline = Pipeline(
        [
            (
                "preprocessor",
                _make_preprocessor(numeric, CATEGORICAL_FEATURES, scale_numeric),
            ),
            ("classifier", clone(estimator)),
        ]
    )
    if model_params:
        pipeline.set_params(**model_params)
    return pipeline


def _metric_values(y_true, prediction, probability) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(y_true, prediction)),
        "precision": float(precision_score(y_true, prediction, zero_division=0)),
        "recall": float(recall_score(y_true, prediction, zero_division=0)),
        "f1": float(f1_score(y_true, prediction, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, probability)),
    }


def _positive_probability(estimator, features: pd.DataFrame) -> np.ndarray:
    classes = list(estimator.named_steps["classifier"].classes_)
    positive_index = classes.index(1)
    return estimator.predict_proba(features)[:, positive_index]


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _save_confusion_plot(metrics: pd.DataFrame, path: Path) -> None:
    figure, axes = plt.subplots(2, 3, figsize=(12, 7), constrained_layout=True)
    for axis, row in zip(axes.flat, metrics.to_dict(orient="records")):
        matrix = np.array([[row["tn"], row["fp"]], [row["fn"], row["tp"]]])
        axis.imshow(matrix, cmap="Blues")
        axis.set_title(row["model"])
        axis.set_xticks([0, 1], labels=["0", "1"])
        axis.set_yticks([0, 1], labels=["0", "1"])
        axis.set_xlabel("التوقع")
        axis.set_ylabel("الحقيقة")
        for (i, j), value in np.ndenumerate(matrix):
            axis.text(j, i, str(value), ha="center", va="center", color="black")
    figure.suptitle("مصفوفات الالتباس — مجموعة الاختبار")
    figure.savefig(path, dpi=140, metadata={"Software": "stage2_modeling.py"})
    plt.close(figure)


def _save_roc_plot(curves: list[tuple[str, np.ndarray, np.ndarray, float]], path: Path) -> None:
    figure, axis = plt.subplots(figsize=(8, 6), constrained_layout=True)
    for name, fpr, tpr, auc in curves:
        axis.plot(fpr, tpr, label=f"{name} (AUC={auc:.3f})")
    axis.plot([0, 1], [0, 1], linestyle="--", color="gray", label="الخط المرجعي")
    axis.set(
        xlabel="False Positive Rate",
        ylabel="True Positive Rate",
        title="منحنيات ROC — مجموعة الاختبار",
    )
    axis.legend(loc="lower right", fontsize=8)
    axis.grid(alpha=0.2)
    figure.savefig(path, dpi=140, metadata={"Software": "stage2_modeling.py"})
    plt.close(figure)


def run() -> dict:
    if not DATA_PATH.is_file():
        raise FileNotFoundError(f"Stage 1 dataset not found: {DATA_PATH}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)

    frame = pd.read_csv(DATA_PATH)
    target_audit = validate_target(frame)
    if set(BASE_FEATURES).difference(frame.columns):
        raise ValueError(
            f"Missing required predictors: {sorted(set(BASE_FEATURES).difference(frame.columns))}"
        )
    validate_features(BASE_FEATURES)

    X = _categorical_input(frame[BASE_FEATURES])
    y = frame[TARGET].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=SEED,
        stratify=y,
    )
    split = {
        "seed": SEED,
        "test_size": TEST_SIZE,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "train_target_counts": {
            str(int(k)): int(v) for k, v in y_train.value_counts().sort_index().items()
        },
        "test_target_counts": {
            str(int(k)): int(v) for k, v in y_test.value_counts().sort_index().items()
        },
        "feature_columns": BASE_FEATURES,
        "prohibited_features_checked": sorted(PROHIBITED_FEATURES),
        "class_imbalance_strategy": "No SMOTE; target ratio is moderately balanced.",
    }
    _write_json(OUTPUT_DIR / "target_validation.json", target_audit)
    _write_json(OUTPUT_DIR / "split_summary.json", split)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    searches: dict[str, GridSearchCV] = {}
    cv_rows = []
    for model_name, (_, parameter_grid, _) in MODEL_SPECS.items():
        search = GridSearchCV(
            estimator=build_pipeline(model_name),
            param_grid=parameter_grid,
            scoring={"f1": "f1", "recall": "recall"},
            refit="f1",
            cv=cv,
            n_jobs=1,
            error_score="raise",
            return_train_score=False,
        )
        search.fit(X_train, y_train)
        searches[model_name] = search
        best_index = int(search.best_index_)
        cv_rows.append(
            {
                "model": model_name,
                "cv_f1": float(search.cv_results_["mean_test_f1"][best_index]),
                "cv_recall": float(search.cv_results_["mean_test_recall"][best_index]),
                "best_params": json.dumps(search.best_params_, sort_keys=True),
            }
        )

    cv_table = pd.DataFrame(cv_rows)
    cv_table.to_csv(OUTPUT_DIR / "cv_model_selection.csv", index=False, float_format="%.6f")
    selected_row = max(
        cv_rows, key=lambda row: (row["cv_f1"], row["cv_recall"], row["model"])
    )
    selected_name = selected_row["model"]
    selected_search = searches[selected_name]
    best_pipeline = selected_search.best_estimator_
    joblib.dump(best_pipeline, OUTPUT_DIR / "best_pipeline.joblib")

    test_rows = []
    curves = []
    for model_name, search in searches.items():
        fitted = search.best_estimator_
        prediction = fitted.predict(X_test)
        probability = _positive_probability(fitted, X_test)
        metrics = _metric_values(y_test, prediction, probability)
        tn, fp, fn, tp = confusion_matrix(y_test, prediction, labels=[0, 1]).ravel()
        test_rows.append(
            {
                "model": model_name,
                **metrics,
                "cv_f1": float(search.cv_results_["mean_test_f1"][search.best_index_]),
                "cv_recall": float(
                    search.cv_results_["mean_test_recall"][search.best_index_]
                ),
                "best_params": json.dumps(search.best_params_, sort_keys=True),
                "tn": int(tn),
                "fp": int(fp),
                "fn": int(fn),
                "tp": int(tp),
            }
        )
        fpr, tpr, _ = roc_curve(y_test, probability)
        curves.append((model_name, fpr, tpr, metrics["roc_auc"]))

    results = pd.DataFrame(test_rows)
    results.to_csv(OUTPUT_DIR / "test_metrics.csv", index=False, float_format="%.6f")
    results[["model", "tn", "fp", "fn", "tp"]].to_csv(
        OUTPUT_DIR / "confusion_matrices.csv", index=False
    )
    _save_confusion_plot(results, CHART_DIR / "confusion_matrices.png")
    _save_roc_plot(curves, CHART_DIR / "roc_curves.png")

    # BUN is deliberately excluded from the primary model because the source
    # derivation/timing is unknown. This paired test uses the same split and
    # exact selected hyperparameters, changing only the presence of BUN.
    bun_features = BASE_FEATURES + [BUN_FEATURE]
    validate_features(bun_features)
    X_with_bun = frame[bun_features].copy()
    X_with_bun = _categorical_input(X_with_bun)
    X_bun_train = X_with_bun.loc[X_train.index]
    X_bun_test = X_with_bun.loc[X_test.index]
    ablation_rows = []
    for label, features, train_features, test_features in (
        ("without_BUN", BASE_FEATURES, X_train, X_test),
        ("with_BUN", bun_features, X_bun_train, X_bun_test),
    ):
        model = build_pipeline(
            selected_name,
            include_bun=(label == "with_BUN"),
            model_params=selected_search.best_params_,
        )
        model.fit(train_features, y_train)
        pred = model.predict(test_features)
        prob = _positive_probability(model, test_features)
        ablation_rows.append(
            {
                "condition": label,
                "model": selected_name,
                "features": json.dumps(features, ensure_ascii=False),
                **_metric_values(y_test, pred, prob),
                "same_split_and_hyperparameters": True,
            }
        )
    pd.DataFrame(ablation_rows).to_csv(
        OUTPUT_DIR / "bun_ablation.csv", index=False, float_format="%.6f"
    )

    importance = permutation_importance(
        best_pipeline,
        X_test,
        y_test,
        scoring="f1",
        n_repeats=5,
        random_state=SEED,
        n_jobs=1,
    )
    importance_table = pd.DataFrame(
        {
            "feature": BASE_FEATURES,
            "mean_f1_decrease": importance.importances_mean,
            "std_f1_decrease": importance.importances_std,
        }
    ).sort_values("mean_f1_decrease", ascending=False)
    importance_table.to_csv(
        OUTPUT_DIR / "permutation_importance.csv", index=False, float_format="%.6f"
    )
    top = importance_table.head(10).sort_values("mean_f1_decrease")
    figure, axis = plt.subplots(figsize=(8, 5), constrained_layout=True)
    axis.barh(top["feature"], top["mean_f1_decrease"], xerr=top["std_f1_decrease"])
    axis.set_xlabel("انخفاض F1 بعد تبديل العمود")
    axis.set_title(f"Permutation importance — {selected_name} (test set)")
    axis.grid(axis="x", alpha=0.2)
    figure.savefig(
        CHART_DIR / "permutation_importance.png",
        dpi=140,
        metadata={"Software": "stage2_modeling.py"},
    )
    plt.close(figure)

    reloaded = joblib.load(OUTPUT_DIR / "best_pipeline.joblib")
    sample = X_test.iloc[[0]]
    expected_prediction = best_pipeline.predict(sample)
    reloaded_prediction = reloaded.predict(sample)
    expected_probability = _positive_probability(best_pipeline, sample)
    reloaded_probability = _positive_probability(reloaded, sample)
    if not (
        np.array_equal(expected_prediction, reloaded_prediction)
        and np.allclose(expected_probability, reloaded_probability)
    ):
        raise RuntimeError("Reloaded pipeline predictions differ from the fitted pipeline.")
    _write_json(
        OUTPUT_DIR / "sample_prediction.json",
        {
            "sample_source": "first row of the fixed test set; identifier omitted",
            "predicted_ckd_present": int(reloaded_prediction[0]),
            "probability_class_1": float(reloaded_probability[0]),
            "reload_prediction_match": True,
            "interpretation": "Dataset label prediction, not a medical diagnosis.",
        },
    )

    _write_report(
        results=results,
        cv_table=cv_table,
        selected_name=selected_name,
        selected_row=selected_row,
        split=split,
        target_audit=target_audit,
        ablation=pd.DataFrame(ablation_rows),
        importance=importance_table,
    )
    return {
        "rows": len(frame),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "selected_model": selected_name,
        "output_dir": str(OUTPUT_DIR),
        "target_validation": target_audit,
    }


def _write_report(
    *,
    results: pd.DataFrame,
    cv_table: pd.DataFrame,
    selected_name: str,
    selected_row: dict,
    split: dict,
    target_audit: dict,
    ablation: pd.DataFrame,
    importance: pd.DataFrame,
) -> None:
    metric_headers = (
        "| الموديل | Accuracy | Precision | Recall | F1 | ROC-AUC | TN | FP | FN | TP |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    )
    metric_lines = [
        f"| {r.model} | {r.accuracy:.3f} | {r.precision:.3f} | {r.recall:.3f} "
        f"| {r.f1:.3f} | {r.roc_auc:.3f} | {r.tn} | {r.fp} | {r.fn} | {r.tp} |"
        for r in results.itertuples()
    ]
    best_result = results.loc[results["model"].eq(selected_name)].iloc[0]
    ablation_lines = [
        f"| {r.condition} | {r.accuracy:.3f} | {r.precision:.3f} | {r.recall:.3f} "
        f"| {r.f1:.3f} | {r.roc_auc:.3f} |"
        for r in ablation.itertuples()
    ]
    top_features = ", ".join(importance.head(5)["feature"].tolist())
    report = f"""# المرحلة الثانية — تصنيف ثنائي لـ CKD

> **تنبيه أساسي:** ده تصنيف لتعريف موجود داخل الداتاسيت، مش تشخيص طبي ولا أداة قرار علاجي. أصل اشتقاق `ckd_stage` غير موثق؛ لذلك الأرقام تصف توافق الموديل مع الـlabel الموجود فقط، ومش تحققًا طبيًا مستقلًا.

## تعريف الهدف وتأكيده

التعريف المعتمد لهذه المرحلة: `No CKD -> 0`، و`Stage 1` لحد `Stage 5 -> 1`، مع استبعاد `Unknown` من نسخة المرحلة الأولى. فحص السكربت الصفوف الـ{target_audit['rows']:,}: مراحل غير معيّنة **{target_audit['unknown_or_unmapped_stages']}**، اختلافات بين المرحلة والهدف **{target_audit['mapping_mismatches']}**. التوزيع هو 0: **{target_audit['target_counts'].get('0', 0):,}** و1: **{target_audit['target_counts'].get('1', 0):,}**. ده تأكيد اتساق داخلي فقط، مش إثبات لطريقة بناء المرحلة الأصلية.

## منع تسرب الهدف

السكربت يرفض برمجيًا أي عمود ممنوع قبل التدريب. لم تدخل الخصائص دي: `participant_id`, `ckd_stage`, `ckd_present`, `egfr`, `serum_creatinine`, `albumin_creatinine_ratio`, `urine_albumin`, `urine_creatinine`. وكمان اتشالت قياسات كلوية/مختبرية أخرى من مجموعة الخصائص الأساسية، ومنها الفوسفور والبيكربونات والكالسيوم وحمض اليوريك. لا اشتقاق للهدف من eGFR أو ACR، ولا تغيير لتعريفه.

الموديل الأساسي استخدم العمر، الجنس، الإثنية، التعليم كفئة (مش ترتيبًا عدديًا)، نسبة الدخل إلى الفقر، BMI، ضغط الدم الانقباضي والانبساطي، وأسئلة تشخيص/علاج السكري والتدخين. BMI اختير بدل إدخال BMI والوزن والطول سوا لتقليل التكرار. توقيت قياس الضغط وBMI وباقي الاستجابات بالنسبة لاشتقاق المرحلة غير موثق؛ اختيارها **لا يثبت** خلوّها من أي تداخل زمني أو تحيز. المفقود في المتغيرات الفئوية يتحول لفئة `Unknown` داخل الـPipeline ولا يُفترض أنه «لا».

## التقسيم والمعالجة

- تقسيم واحد ثابت: 80/20، `random_state=42`، مع stratification.
- تدريب: **{split['train_rows']:,}** صف؛ اختبار: **{split['test_rows']:,}** صف.
- توزيع التدريب (0/1): **{split['train_target_counts'].get('0', 0):,}/{split['train_target_counts'].get('1', 0):,}**؛ الاختبار: **{split['test_target_counts'].get('0', 0):,}/{split['test_target_counts'].get('1', 0):,}**.
- التعويض العددي بالوسيط، والفئوي بـ`Unknown` ثم One-Hot Encoding مع `handle_unknown='ignore'`. الموديلات الستة كلّها داخل Pipeline؛ أي تعويض وترميز وتقييس اتعمل fit له على التدريب فقط، بما فيه كل طيات التحقق.
- Logistic Regression وKNN عليهما StandardScaler للمتغيرات العددية فقط؛ موديلات الأشجار بلا scaling.
- ما استخدمناش SMOTE؛ النسبة بين الفئتين معتدلة نسبيًا.

## ضبط واختيار الموديل

اتجرّبت Dummy baseline وLogistic Regression وKNN وDecision Tree وRandom Forest وGradient Boosting. استخدمنا StratifiedKFold من 5 طيات وGridSearchCV صغير على بيانات التدريب فقط. الاختيار أعلى متوسط F1 في الـCV، وعند التعادل Recall أعلى؛ ده يوازن استرجاع الحالات الموجبة مع الدقة فيهم، بدل تحسين Recall وحده على حساب الإنذارات الكاذبة. الموديل المختار: **{selected_name}**؛ CV F1 **{selected_row['cv_f1']:.3f}** وCV Recall **{selected_row['cv_recall']:.3f}**.

## نتائج الاختبار الثابت

كل الأرقام التالية من مجموعة الاختبار نفسها (n={split['test_rows']:,})، وكل نموذج اتقيّم مرة على نفس الصفوف:

{metric_headers[0]}
{metric_headers[1]}
{chr(10).join(metric_lines)}

للموديل المختار **{selected_name}**: Recall={best_result['recall']:.3f} مع F1={best_result['f1']:.3f}. مصفوفة الالتباس مرتبة [TN, FP, FN, TP] ومجموعها {int(best_result['tn'] + best_result['fp'] + best_result['fn'] + best_result['tp'])}، أي حجم الاختبار كله. ROC-AUC يقيس ترتيب الاحتمالات عبر العتبات، مش جودة تشخيصية.

## حساسية BUN وPermutation importance

BUN مستبعد من الموديل الأساسي لأن علاقته بتكوين المرحلة وتوقيت القياس غير موثقين. المقارنة الجانبية تستخدم نفس split ونفس نوع الموديل ونفس أفضل hyperparameters، وتغيّر وجود BUN فقط:

| الحالة | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
{chr(10).join(ablation_lines)}

فرق الأداء لا يثبت تسربًا أو ينفيه؛ ما زال مصدر اشتقاق المرحلة وتوقيت التحاليل غير معروفين. Permutation importance حُسب على الاختبار بـF1 وخمس تبديلات ثابتة؛ أعلى أعمدة: {top_features}. دي حساسية أداء لتبديل عمود، مش سببية ولا برهان على غياب التسرب. الترابط بين المتغيرات قد يوزع الأهمية أو يخفيها.

## قرار التصميم، بدائل مرفوضة ومخاطر

| البديل/القرار | السبب | الخطر أو الحد |
|---|---|---|
| إدخال eGFR أو الكرياتينين أو ACR/مكونات البول | مستبعدة لاحتمال كونها مدخلات بناء المرحلة/الهدف، وممنوعة صراحة | قد يقل الأداء؛ ده مقصود لتجنب إعادة إدخال تعريف الهدف |
| إدخال BUN في النموذج الأساسي | مرفوض مؤقتًا لعدم وضوح دوره وتوقيته؛ اختبرناه منفصلًا فقط | المقارنة لا تحسم إن كان تسربًا |
| اعتبار التعليم رقمًا ترتيبيًا | مرفوض؛ الأكواد فئات ولا يوجد دليل هنا يبرر مسافات ترتيبية | One-Hot قد يزيد عدد الأعمدة |
| SMOTE | مرفوض لأن النسبة ليست شديدة الاختلال | لا يعالج أي تحيز تمثيل آخر |
| تعويض المفقود قبل التقسيم أو على كامل البيانات | مرفوض؛ يسبب تسرب معلومات إحصائية | الـPipeline يحصر الملاءمة بكل طية تدريب |
| التعامل مع النتيجة كتشخيص CKD | مرفوض؛ تعريف المرحلة الأصلي غير موثق | لا يصلح للاستخدام السريري أو التعميم على السكان |

## أسئلة متوقعة من المدرّس

**س: هل التقييم يثبت أن الموديل يشخص مرض الكلى؟**  
ج: لا. يختبر التنبؤ بتصنيف الداتاسيت فقط؛ لازم توثيق مصدر المرحلة وتحقق طبي مستقل قبل أي استنتاج سريري.

**س: ليه لم نستخدم eGFR والكرياتينين وACR؟**  
ج: لأنها قد تكون مكونات/مدخلات اشتقاق المرحلة؛ استخدامها قد يجعل النموذج يعيد إنتاج الهدف بدل توقعه من ميزات مستقلة.

**س: ليه اخترتوا F1 بدل أعلى Recall؟**  
ج: الاختيار أعلى F1 في CV مع Recall ككاسر تعادل؛ Recall منفردًا قد يرفع الإيجابيات الكاذبة. المفاضلة هنا لا تمثل عتبة سريرية.

**س: هل فحص permutation importance يثبت عدم وجود تسرب؟**  
ج: لا. هو تحليل حساسية وصفي على اختبار ثابت، وليس اختبارًا للسبب أو للتوقيت أو لمصدر الهدف.

**س: إزاي اتأكدتوا إن التحويلات ما شافتش الاختبار؟**  
ج: كل imputation وOHE وscaling داخل Pipeline؛ GridSearchCV وfit للنهائي على بيانات التدريب فقط. مجموعة الاختبار استخدمت للتقييم والتحليل التفسيري فقط.

## الملفات والتشغيل

- النموذج الكامل المحفوظ: `outputs/stage2/best_pipeline.joblib`؛ أُعيد تحميله ومقارنة توقعه واحتماله بعينة اختبار، والتطابق **ناجح**.
- النتائج: `test_metrics.csv`, `cv_model_selection.csv`, `confusion_matrices.csv`, `bun_ablation.csv`, `permutation_importance.csv`.
- التحقق والتقسيم: `target_validation.json`, `split_summary.json`, `sample_prediction.json`.
- الرسوم: `charts/roc_curves.png`, `charts/confusion_matrices.png`, `charts/permutation_importance.png`.
- التقرير: `outputs/stage2/phase2_report.md`.
- التشغيل من مجلد المشروع: `python stage2_modeling.py`؛ الاختبارات: `python -m unittest discover -s tests -v`.

المسارات نسبية لمكان السكربت. التشغيل يعيد توليد ملفات `outputs/stage2/` فقط، ولا يكتب فوق ملفات المرحلة الأولى أو المصدر الأصلي.
"""
    (OUTPUT_DIR / "phase2_report.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
