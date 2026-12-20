from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.base import clone
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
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
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier


CKD_SOURCE_NAME = "Prepared CKD example"
CKD_TARGET = "ckd_present"
CKD_FEATURES = [
    "age", "poverty_income_ratio", "bmi", "bp_systolic", "bp_diastolic",
    "gender", "ethnicity", "education_level", "diabetes_diagnosed",
    "insulin_use", "diabetes_pills", "ever_smoked", "current_smoker",
]
CKD_PROHIBITED = {
    "participant_id",
    "ckd_stage",
    "ckd_present",
    "egfr",
    "serum_creatinine",
    "albumin_creatinine_ratio",
    "urine_albumin",
    "urine_creatinine",
    "blood_urea_nitrogen",
}

# Coded survey answers are categories, even though the CSV stores them as
# numbers. Treating education/diabetes/smoking codes as measurements would
# make means, correlations and scaling meaningless.
CKD_CODED_CATEGORICAL = {
    "education_level", "diabetes_diagnosed", "insulin_use",
    "diabetes_pills", "ever_smoked", "current_smoker",
}
CKD_STRUCTURAL_MISSING = {
    "insulin_use": "only asked when relevant to diabetes care",
    "diabetes_pills": "only asked when relevant to diabetes care",
    "current_smoker": "only asked of people who have smoked",
}
CKD_LABELS = {
    "ckd_present": {0: "No CKD label (0)", 1: "CKD label (1)"},
    "education_level": {1: "Less than 9th grade", 2: "9th-11th grade", 3: "High school / GED", 4: "Some college / Associate degree", 5: "College graduate or above"},
    "diabetes_diagnosed": {1: "Yes", 2: "No", 3: "Borderline"},
    "insulin_use": {1: "Yes", 2: "No"},
    "diabetes_pills": {1: "Yes", 2: "No"},
    "ever_smoked": {1: "Yes", 2: "No"},
    "current_smoker": {1: "Every day", 2: "Some days", 3: "Not at all"},
}


def display_value(column, value, ckd_mode=False):
    """Human-readable label for display only; underlying data is unchanged."""
    if value is None or (isinstance(value, float) and np.isnan(value)) or pd.isna(value):
        if ckd_mode and column in CKD_STRUCTURAL_MISSING:
            return "Not applicable / missing"
        return "Missing"
    if ckd_mode and column in CKD_LABELS:
        try:
            key = int(float(value))
        except (TypeError, ValueError):
            key = value
        return CKD_LABELS[column].get(key, str(value))
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def display_series(frame, column, ckd_mode=False):
    return frame[column].map(lambda v: display_value(column, v, ckd_mode))


def analysis_numeric_columns(frame, ckd_mode=False):
    """Numeric measurements for EDA/charts (not IDs or coded categories)."""
    cols = numeric_columns(frame)
    if ckd_mode:
        cols = [c for c in cols if c not in CKD_CODED_CATEGORICAL and c not in {"participant_id", CKD_TARGET}]
    return cols


def analysis_categorical_columns(frame, ckd_mode=False):
    cols = categorical_columns(frame)
    if ckd_mode:
        cols += [c for c in frame.columns if c in CKD_CODED_CATEGORICAL and c not in cols]
    return cols


def format_number(value, decimals=2):
    if value is None or pd.isna(value):
        return "-"
    value = float(value)
    if abs(value) >= 1000:
        return f"{value:,.0f}"
    if abs(value) >= 100:
        return f"{value:,.1f}"
    return f"{value:,.{decimals}f}"


def skew_summary(series):
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        return {"count": 0, "mean": np.nan, "median": np.nan, "skew": 0.0, "min": np.nan, "max": np.nan}
    return {
        "count": int(len(values)), "mean": float(values.mean()),
        "median": float(values.median()), "skew": float(values.skew()) if len(values) > 2 else 0.0,
        "min": float(values.min()), "max": float(values.max()),
    }


def clean_column_names(frame: pd.DataFrame) -> pd.DataFrame:
    """Make uploaded column names unique and usable as widget labels."""
    frame = frame.copy()
    names, seen = [], {}
    for i, column in enumerate(frame.columns):
        name = str(column).strip() or f"column_{i + 1}"
        if name.lower().startswith("unnamed:"):
            name = f"column_{i + 1}"
        count = seen.get(name, 0)
        seen[name] = count + 1
        names.append(name if count == 0 else f"{name}_{count + 1}")
    frame.columns = names
    return frame


def validate_frame(frame: pd.DataFrame) -> pd.DataFrame:
    frame = clean_column_names(frame)
    if frame.empty or len(frame.columns) == 0:
        raise ValueError("The file is empty. Upload a file with rows and columns.")
    return frame


def read_uploaded(file) -> pd.DataFrame:
    name = file.name.lower()
    if name.endswith(".csv"):
        return validate_frame(pd.read_csv(file))
    if name.endswith(".xlsx") or name.endswith(".xls"):
        return validate_frame(pd.read_excel(file))
    raise ValueError("Unsupported file format. Upload CSV or Excel only.")


def is_ckd_example(source_name: str | None) -> bool:
    return source_name == CKD_SOURCE_NAME


def suggest_target(frame: pd.DataFrame) -> str | None:
    """Pick an obvious binary target for a generic dataset, if one exists."""
    preferred = ["ckd_present", "income", "target", "label", "class", "outcome", "y"]
    lower = {str(c).lower(): c for c in frame.columns}
    for name in preferred:
        if name in lower and frame[lower[name]].dropna().nunique() == 2:
            return lower[name]
    binary = [c for c in frame.columns if frame[c].dropna().nunique() == 2]
    return binary[-1] if binary else None


def sensible_features(frame: pd.DataFrame, target: str | None, ckd_mode: bool = False) -> list[str]:
    if ckd_mode:
        return [c for c in CKD_FEATURES if c in frame.columns]
    features = []
    for column in frame.columns:
        if column == target:
            continue
        values = frame[column].dropna()
        if values.empty or values.nunique() <= 1:
            continue
        # Skip obvious IDs / free text: almost every row is unique.
        if len(values) > 20 and values.nunique() / len(values) > 0.95:
            continue
        if column == "fnlwgt":
            continue
        if column.endswith("_num") and column[:-4] in frame.columns:
            continue
        if column not in numeric_columns(frame) and values.nunique() > 30:
            continue
        features.append(column)
    return features[:30]


def default_preprocessing_config(frame: pd.DataFrame, source_name: str | None) -> dict:
    ckd_mode = is_ckd_example(source_name)
    target = CKD_TARGET if ckd_mode else suggest_target(frame)
    return {
        "target": target,
        "features": sensible_features(frame, target, ckd_mode),
        "numeric_fill": "median",
        "categorical_fill": "Unknown",
        "scaling": "StandardScaler",
        "encoding": "One-Hot",
        "test_size": 0.2,
        "random_state": 42,
        "ckd_mode": ckd_mode,
    }


def set_loaded_dataset(state, frame: pd.DataFrame, source_name: str) -> None:
    """Load data and clear every result that belonged to the previous dataset."""
    frame = validate_frame(frame)
    state["current_frame"] = frame.copy(deep=True)
    state["original_frame"] = frame.copy(deep=True)
    state["data_source_name"] = source_name
    state["preprocessing_config"] = default_preprocessing_config(frame, source_name)
    state["trained_model"] = None
    state["training_metrics"] = None
    state["last_chart_html"] = None
    state["cleaning_audit"] = None


def numeric_columns(frame: pd.DataFrame) -> list[str]:
    return frame.select_dtypes(include=np.number).columns.tolist()


def categorical_columns(frame: pd.DataFrame) -> list[str]:
    return [column for column in frame.columns if column not in numeric_columns(frame)]


def missing_table(frame: pd.DataFrame) -> pd.DataFrame:
    counts = frame.isna().sum()
    return pd.DataFrame(
        {
            "column": frame.columns,
            "missing_count": counts.to_numpy(),
            "missing_percent": np.round(counts.to_numpy() / len(frame) * 100, 2) if len(frame) else 0,
        }
    ).sort_values("missing_count", ascending=False)


def duplicate_count(frame: pd.DataFrame) -> int:
    return int(frame.duplicated().sum())


def iqr_outliers(frame: pd.DataFrame, column: str) -> tuple[int, float, float]:
    values = pd.to_numeric(frame[column], errors="coerce").dropna()
    if values.empty:
        return 0, float("nan"), float("nan")
    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    count = int(((values < lower) | (values > upper)).sum())
    return count, float(lower), float(upper)


def apply_cleaning(
    frame: pd.DataFrame,
    *,
    drop_duplicates: bool,
    drop_high_missing_columns: float | None,
    numeric_method: str | None,
    categorical_method: str | None,
    protected_columns: set[str] | None = None,
    ckd_mode: bool = False,
) -> tuple[pd.DataFrame, dict]:
    cleaned = frame.copy()
    before = {"rows": len(cleaned), "missing_cells": int(cleaned.isna().sum().sum())}
    if drop_duplicates:
        cleaned = cleaned.drop_duplicates()

    if drop_high_missing_columns is not None:
        threshold = drop_high_missing_columns / 100
        protected = protected_columns or set()
        keep = [c for c in cleaned.columns if cleaned[c].isna().mean() <= threshold or c in protected]
        cleaned = cleaned[keep]

    numeric = analysis_numeric_columns(cleaned, ckd_mode)
    categorical = analysis_categorical_columns(cleaned, ckd_mode)
    if numeric_method == "median":
        cleaned[numeric] = cleaned[numeric].apply(
            lambda series: series.fillna(series.median())
        )
    elif numeric_method == "mean":
        cleaned[numeric] = cleaned[numeric].apply(
            lambda series: series.fillna(series.mean())
        )

    if categorical_method == "unknown":
        cleaned[categorical] = cleaned[categorical].fillna("Unknown")
    elif categorical_method == "mode":
        for column in categorical:
            mode = cleaned[column].mode(dropna=True)
            if not mode.empty:
                cleaned[column] = cleaned[column].fillna(mode.iloc[0])

    after = {
        "rows": len(cleaned),
        "missing_cells": int(cleaned.isna().sum().sum()),
        "columns": len(cleaned.columns),
    }
    return cleaned, {"before": before, "after": after}


def strongest_correlations(frame: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    ckd_like = CKD_TARGET in frame.columns
    numeric = frame[analysis_numeric_columns(frame, ckd_like)]
    if numeric.shape[1] < 2:
        return pd.DataFrame(columns=["pair", "correlation"])
    matrix = numeric.corr()
    rows = []
    for i, first in enumerate(matrix.columns):
        for second in matrix.columns[i + 1 :]:
            rows.append(
                {"pair": f"{first} - {second}", "correlation": float(matrix.loc[first, second])}
            )
    return pd.DataFrame(rows).dropna().sort_values(
        "correlation", key=lambda values: values.abs(), ascending=False
    ).head(limit)


def make_preprocessor(
    numeric_features: list[str],
    categorical_features: list[str],
    numeric_fill: str,
    categorical_fill: str,
    scaling: str,
    encoding: str = "One-Hot",
) -> ColumnTransformer:
    numeric_steps = [
        ("imputer", SimpleImputer(strategy=numeric_fill)),
    ]
    if scaling == "StandardScaler":
        numeric_steps.append(("scaler", StandardScaler()))
    elif scaling == "MinMaxScaler":
        from sklearn.preprocessing import MinMaxScaler

        numeric_steps.append(("scaler", MinMaxScaler()))

    categorical_steps = [
        (
            "imputer",
            SimpleImputer(strategy="constant", fill_value="Unknown")
            if categorical_fill == "Unknown"
            else SimpleImputer(strategy="most_frequent"),
        ),
    ]
    if encoding == "Label (documented)":
        from sklearn.preprocessing import OrdinalEncoder

        categorical_steps.append(
            (
                "label",
                OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
            )
        )
    else:
        categorical_steps.append(
            ("onehot", OneHotEncoder(handle_unknown="ignore"))
        )
    transformers = []
    if numeric_features:
        transformers.append(("numeric", Pipeline(numeric_steps), numeric_features))
    if categorical_features:
        transformers.append(("categorical", Pipeline(categorical_steps), categorical_features))
    if not transformers:
        raise ValueError("Choose at least one training feature.")
    return ColumnTransformer(transformers, sparse_threshold=0.0)


def binary_target(frame: pd.DataFrame, target: str) -> tuple[pd.Series | None, str]:
    values = frame[target].dropna()
    unique = values.unique().tolist()
    if len(unique) != 2:
        return None, f"Target must have exactly 2 non-empty classes; found {len(unique)}."
    if pd.api.types.is_numeric_dtype(values):
        mapped = pd.to_numeric(values, errors="coerce")
        sorted_values = sorted(mapped.dropna().unique().tolist())
        if len(sorted_values) == 2:
            mapping = {sorted_values[0]: 0, sorted_values[1]: 1}
            return frame[target].map(mapping), "Numeric binary target mapped to 0 and 1."
    mapping = {value: index for index, value in enumerate(sorted(unique, key=str))}
    labels = ", ".join(f"{value}={index}" for value, index in mapping.items())
    return frame[target].map(mapping), f"Target mapped to 0 and 1 ({labels})."


def _model_pipelines(numeric, categorical, numeric_fill, categorical_fill, scaling, encoding, random_state):
    def pipe(estimator, scale):
        return Pipeline([
            ("preprocessor", make_preprocessor(numeric, categorical, numeric_fill, categorical_fill, scale, encoding)),
            ("classifier", estimator),
        ])

    soft_voting = VotingClassifier(
        estimators=[
            ("logistic", LogisticRegression(max_iter=1000, random_state=random_state)),
            ("random_forest", RandomForestClassifier(random_state=random_state, n_jobs=1)),
            ("gradient_boosting", GradientBoostingClassifier(random_state=random_state)),
        ],
        voting="soft",
    )
    return {
        "Dummy": pipe(DummyClassifier(strategy="most_frequent"), "None"),
        "LogisticRegression": pipe(LogisticRegression(max_iter=1000, random_state=random_state), scaling),
        "KNN": pipe(KNeighborsClassifier(n_jobs=1), scaling),
        "DecisionTree": pipe(DecisionTreeClassifier(random_state=random_state), "None"),
        "RandomForest": pipe(RandomForestClassifier(random_state=random_state, n_jobs=1), "None"),
        "GradientBoosting": pipe(GradientBoostingClassifier(random_state=random_state), "None"),
        # Soft voting averages probabilities. Scaling is included because
        # Logistic Regression is one of its members; trees are not harmed by it.
        "SoftVoting": pipe(soft_voting, scaling),
    }


def train_compare_models(
    frame: pd.DataFrame,
    target: str,
    features: list[str],
    test_size: float,
    random_state: int,
    numeric_fill: str,
    categorical_fill: str,
    scaling: str,
    label_encoding: str,
) -> dict:
    if target not in frame or len(features) == 0:
        raise ValueError("Choose a target and at least one feature.")
    if target in features:
        raise ValueError("The target cannot also be a training feature.")
    y, message = binary_target(frame, target)
    if y is None:
        raise ValueError(message)
    valid = y.notna() & frame[features].notna().any(axis=1)
    X = frame.loc[valid, features].copy()
    y = y.loc[valid].astype(int)
    if y.nunique() != 2 or y.value_counts().min() < 5:
        raise ValueError("Each target class needs at least 5 usable rows for a stratified split and cross-validation.")

    numeric = [c for c in features if c in numeric_columns(X) and c not in CKD_CODED_CATEGORICAL]
    categorical = [column for column in features if column not in numeric]
    for column in categorical:
        X[column] = X[column].map(lambda value: str(value) if pd.notna(value) else np.nan)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y,
    )
    pipelines = _model_pipelines(
        numeric, categorical, numeric_fill, categorical_fill, scaling, label_encoding, random_state
    )
    folds = int(min(5, y_train.value_counts().min()))
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=random_state)

    rows, matrices, trained, roc_curves = [], {}, {}, {}
    for name, pipeline in pipelines.items():
        # Selection evidence comes from training data only.
        scores = cross_validate(
            clone(pipeline), X_train, y_train, cv=cv,
            scoring={"f1": "f1", "recall": "recall"}, n_jobs=1,
        )
        pipeline.fit(X_train, y_train)
        prediction = pipeline.predict(X_test)
        probability = pipeline.predict_proba(X_test)[:, 1]
        fpr, tpr, _ = roc_curve(y_test, probability)
        roc_curves[name] = {"fpr": fpr.tolist(), "tpr": tpr.tolist()}
        tn, fp, fn, tp = confusion_matrix(y_test, prediction, labels=[0, 1]).ravel()
        rows.append({
            "model": name,
            "cv_f1": float(scores["test_f1"].mean()),
            "cv_recall": float(scores["test_recall"].mean()),
            "accuracy": float(accuracy_score(y_test, prediction)),
            "precision": float(precision_score(y_test, prediction, zero_division=0)),
            "recall": float(recall_score(y_test, prediction, zero_division=0)),
            "f1": float(f1_score(y_test, prediction, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_test, probability)),
            "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        })
        matrices[name] = [[int(tn), int(fp)], [int(fn), int(tp)]]
        trained[name] = pipeline

    metrics = pd.DataFrame(rows)
    candidates = metrics[metrics["model"] != "Dummy"]
    best_name = candidates.sort_values(["cv_f1", "cv_recall"], ascending=False).iloc[0]["model"]
    return {
        "metrics": metrics,
        "matrices": matrices,
        "roc_curves": roc_curves,
        "trained": trained,
        "best_name": best_name,
        "best_pipeline": trained[best_name],
        "selection_rule": f"Highest {folds}-fold cross-validation F1 on training data; Recall breaks ties. Test data is only for final reporting.",
        "cv_folds": folds,
        "target": target,
        "features": list(features),
        "target_message": message,
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "train_counts": y_train.value_counts().sort_index().to_dict(),
        "test_counts": y_test.value_counts().sort_index().to_dict(),
    }


def model_download_bytes(pipeline: Pipeline) -> bytes:
    import joblib

    buffer = io.BytesIO()
    joblib.dump(pipeline, buffer)
    return buffer.getvalue()


# ---------- Robust dark-theme charts (Plotly) ----------
PLOTLY_TEMPLATE = "plotly_dark"
CHART_COLORS = ["#2DD4BF", "#60A5FA", "#FBBF24", "#A78BFA", "#FB7185", "#34D399"]


def _style_figure(fig, title: str, x_title: str | None = None, y_title: str | None = None):
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title=title,
        paper_bgcolor="#0B1220",
        plot_bgcolor="#111C2E",
        font={"color": "#E5EDF7"},
        margin={"l": 50, "r": 30, "t": 60, "b": 50},
        legend={"bgcolor": "rgba(0,0,0,0)"},
    )
    if x_title:
        fig.update_xaxes(title=x_title, gridcolor="#26364D", tickformat=",.3~g", separatethousands=True)
    if y_title:
        fig.update_yaxes(title=y_title, gridcolor="#26364D", tickformat=",.3~g", separatethousands=True)
    return fig


def build_chart(frame: pd.DataFrame, chart_type: str, x: str | None = None, y: str | None = None,
                log_scale: bool = False, ckd_mode: bool = False):
    """Build every supported chart from validated/aggregated data.

    Log scale is only a display choice for extremely skewed positive
    measurements (e.g. urine_albumin). It never changes the data and it does
    not fix missing values. Zeros are handled with log1p where needed.
    """
    import plotly.express as px

    if frame is None or frame.empty:
        raise ValueError("Load a dataset with rows before drawing a chart.")
    numeric = analysis_numeric_columns(frame, ckd_mode)

    if chart_type == "Correlation":
        usable = [c for c in numeric if frame[c].dropna().nunique() > 1]
        if len(usable) < 2:
            raise ValueError("Correlation needs at least two non-constant numeric columns.")
        corr = frame[usable].corr(numeric_only=True)
        fig = px.imshow(corr, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
        fig.update_traces(hovertemplate="%{y} vs %{x}<br>Correlation: %{z:.3f}<extra></extra>")
        fig.update_xaxes(tickangle=-35)
        return _style_figure(fig, "Correlation heatmap (measurements only)", "", "")

    if chart_type in {"Histogram", "Box"}:
        if not x or x not in numeric:
            raise ValueError("Choose a numeric measurement column.")
        values = pd.to_numeric(frame[x], errors="coerce").dropna()
        if values.empty:
            raise ValueError(f"'{x}' has no numeric values to plot.")
        use_log = bool(log_scale and values.min() >= 0 and values.max() > 0)
        if chart_type == "Box":
            use_log = bool(log_scale and values.min() > 0)
        if chart_type == "Histogram":
            if use_log:
                plotted = np.log1p(values)
                data = pd.DataFrame({x: plotted})
                bins = min(40, max(10, int(np.sqrt(len(values)))))
                fig = px.histogram(data, x=x, nbins=bins, color_discrete_sequence=CHART_COLORS)
                fig.update_traces(hovertemplate="log1p range: %{x:.2f}<br>Count: %{y:,}<extra></extra>")
                fig = _style_figure(fig, f"Distribution of {x} (log scale)", f"log1p({x})", "Count")
                fig.update_yaxes(tickformat=",d")
                return fig
            data = pd.DataFrame({x: values})
            bins = 1 if values.nunique() == 1 else min(40, max(10, int(np.sqrt(len(values)))))
            fig = px.histogram(data, x=x, nbins=bins, color_discrete_sequence=CHART_COLORS)
            fig.update_traces(hovertemplate=f"{x}: %{{x:,.3~g}}<br>Count: %{{y:,}}<extra></extra>")
            fig = _style_figure(fig, f"Distribution of {x}", x, "Count")
            fig.update_yaxes(tickformat=",d")
            return fig
        data = pd.DataFrame({x: values})
        fig = px.box(data, y=x, points="outliers", color_discrete_sequence=CHART_COLORS, log_y=use_log)
        fig.update_traces(hovertemplate=f"{x}: %{{y:,.3~g}}<extra></extra>")
        title = f"Box plot of {x}" + (" (log scale)" if use_log else "")
        fig = _style_figure(fig, title, "", f"{x} (log scale)" if use_log else x)
        fig.update_yaxes(tickformat=",d")
        return fig

    if chart_type == "Bar":
        if not x or x not in frame.columns or not y or y not in numeric:
            raise ValueError("Choose a category column and a numeric measurement.")
        data = pd.DataFrame({x: display_series(frame, x, ckd_mode), y: pd.to_numeric(frame[y], errors="coerce")}).dropna(subset=[y])
        grouped = data.groupby(x, as_index=False).agg(**{y: (y, "mean"), "rows": (y, "size")}).sort_values(y, ascending=False)
        other_rows = int(grouped.iloc[20:]["rows"].sum()) if len(grouped) > 20 else 0
        grouped = grouped.head(20)
        fig = px.bar(grouped, x=x, y=y, color_discrete_sequence=CHART_COLORS,
                     text=grouped[y].map(lambda v: f"{v:,.2f}"))
        fig.update_traces(textposition="outside",
                          hovertemplate="%{x}<br>Mean " + y + ": %{y:,.2f}<br>Rows: %{customdata:,}<extra></extra>",
                          customdata=grouped[["rows"]].to_numpy())
        fig.update_xaxes(tickangle=-35, tickformat=None)
        return _style_figure(fig, f"Mean {y} by {x}", x, f"Mean {y}")

    if chart_type == "Count":
        if not x or x not in frame.columns:
            raise ValueError("Choose a column.")
        labels = display_series(frame, x, ckd_mode)
        counts = labels.value_counts(dropna=False)
        other = int(counts.iloc[20:].sum()) if len(counts) > 20 else 0
        counts = counts.head(20)
        data = counts.rename_axis(x).reset_index(name="count")
        if other:
            data = pd.concat([data, pd.DataFrame([{x: "Other", "count": other}])], ignore_index=True)
        data["percent"] = data["count"] / len(frame) * 100
        fig = px.bar(data, x=x, y="count", color_discrete_sequence=CHART_COLORS,
                     text=data["percent"].map(lambda v: f"{v:.1f}%"))
        fig.update_traces(textposition="outside",
                          hovertemplate="%{x}<br>Count: %{y:,}<br>Share: %{text}<extra></extra>")
        fig.update_xaxes(tickangle=-35, tickformat=None)
        fig = _style_figure(fig, f"Count of {x} values", x, "Count")
        fig.update_yaxes(tickformat=",d")
        return fig

    if chart_type in {"Scatter", "Line"}:
        if not x or not y:
            raise ValueError("Choose X and Y columns.")
        if y not in numeric:
            raise ValueError("Y must be a numeric measurement column.")
        data = frame[[x, y]].copy()
        data[y] = pd.to_numeric(data[y], errors="coerce")
        data = data.dropna(subset=[y])
        if data.empty:
            raise ValueError("There are no usable Y values for this chart.")
        x_is_numeric = x in numeric
        use_log = bool(log_scale and data[y].min() > 0)
        if chart_type == "Scatter":
            if x_is_numeric:
                data[x] = pd.to_numeric(data[x], errors="coerce")
                data = data.dropna(subset=[x])
            else:
                data[x] = display_series(data, x, ckd_mode)
                top = data[x].value_counts().head(20).index
                data = data[data[x].isin(top)]
            if len(data) > 5000:
                data = data.sample(5000, random_state=42)
            fig = px.scatter(data, x=x, y=y, opacity=0.65, color_discrete_sequence=CHART_COLORS, log_y=use_log)
            fig.update_traces(hovertemplate=f"{x}: %{{x}}<br>{y}: %{{y:,.3~g}}<extra></extra>")
            if not x_is_numeric:
                fig.update_xaxes(tickangle=-35, tickformat=None)
            return _style_figure(fig, f"{y} versus {x}" + (" (log Y)" if use_log else ""),
                                 x, f"{y} (log scale)" if use_log else y)
        # Line: aggregate duplicate X values, never raw row order.
        if x_is_numeric:
            data[x] = pd.to_numeric(data[x], errors="coerce")
            data = data.dropna(subset=[x]).groupby(x, as_index=False)[y].mean().sort_values(x)
            if len(data) > 500:
                data["bin"] = pd.cut(data[x], bins=500)
                data = data.groupby("bin", observed=True).agg({x: "mean", y: "mean"}).dropna().sort_values(x)
        else:
            data[x] = display_series(data, x, ckd_mode)
            data = data.groupby(x, as_index=False)[y].mean()
            data = data.sort_values(y, ascending=False).head(30).sort_values(y)
        if data.empty:
            raise ValueError("There are no usable X/Y pairs for a line chart.")
        fig = px.line(data, x=x, y=y, markers=len(data) <= 100,
                      color_discrete_sequence=CHART_COLORS, log_y=use_log)
        fig.update_traces(hovertemplate=f"{x}: %{{x}}<br>Mean {y}: %{{y:,.3~g}}<extra></extra>")
        if not x_is_numeric:
            fig.update_xaxes(tickangle=-35, tickformat=None)
        return _style_figure(fig, f"Mean {y} by {x}" + (" (log Y)" if use_log else ""),
                             x, f"Mean {y} (log scale)" if use_log else f"Mean {y}")

    raise ValueError(f"Unsupported chart type: {chart_type}")

def dataframe_csv_bytes(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False).encode("utf-8")


def dataframe_excel_bytes(frame: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Cleaned_Data")
    return buffer.getvalue()


def analysis_summary_text(frame: pd.DataFrame, source_name: str, result: dict | None = None) -> str:
    lines = [
        "# Data Mining application summary",
        "",
        f"Source: {source_name or 'Uploaded dataset'}",
        f"Rows: {len(frame):,}",
        f"Columns: {len(frame.columns):,}",
        f"Numeric columns: {len(numeric_columns(frame)):,}",
        f"Categorical columns: {len(categorical_columns(frame)):,}",
        f"Missing cells: {int(frame.isna().sum().sum()):,}",
        f"Duplicate rows: {duplicate_count(frame):,}",
        "",
        "## Highest missing-value rates",
        missing_table(frame).head(15).to_string(index=False),
    ]
    if result:
        lines += [
            "", "## Model comparison",
            f"Target: {result.get('target')}",
            f"Selected by cross-validation: {result.get('best_name')}",
            str(result.get("selection_rule", "")),
            result["metrics"].round(4).to_string(index=False),
        ]
    return "\n".join(lines) + "\n"
