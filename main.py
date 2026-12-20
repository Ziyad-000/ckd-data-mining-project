"""Phase 1 only: source-faithful CKD data cleaning and exploratory analysis."""

from __future__ import annotations

import json
import hashlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "CKD_NHANES_2021_2023.csv"
OUTPUT_DIR = ROOT / "outputs" / "stage1_qa_followup"
CHART_DIR = OUTPUT_DIR / "charts"

UNKNOWN_STAGE = "Unknown"
NO_CKD_STAGE = "No CKD"
STAGE_ORDER = [
    NO_CKD_STAGE,
    "Stage 1 (Kidney Damage)",
    "Stage 2 (Mildly Decreased)",
    "Stage 3a (Mild-Moderate)",
    "Stage 3b (Moderate-Severe)",
    "Stage 4 (Severely Decreased)",
    "Stage 5 (Kidney Failure)",
]

# The file uses renamed NHANES variables; these labels come from the official
# August 2021-August 2023 codebooks, not from assumptions about numeric codes.
CODEBOOK_URLS = {
    "diabetes_diagnosed": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm",
    "insulin_use": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm",
    "diabetes_pills": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm",
    "ever_smoked": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm",
    "current_smoker": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm",
    "education_level": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm",
}

NHANES_FILE_URLS = {
    "DEMO_L": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm",
    "DIQ_L": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm",
    "SMQ_L": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm",
    "BMX_L": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BMX_L.htm",
    "BPXO_L": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BPXO_L.htm",
    "BIOPRO_L": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BIOPRO_L.htm",
    "ALB_CR_L": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/ALB_CR_L.htm",
}

# Crosswalk status is deliberately conservative: the exported CSV renamed
# columns and does not retain original NHANES variable names or row-level joins.
NHANES_CROSSWALK = {
    "participant_id": ("SEQN", "candidate", "DEMO_L documents SEQN as respondent sequence number; local file does not retain the original field name.", "DEMO_L"),
    "age": ("RIDAGEYR", "candidate", "Official label is age in years at screening; local field is renamed, so row-level provenance is unverified.", "DEMO_L"),
    "gender": ("RIAGENDR", "supported_by_labels_and_counts", "Official label/category counts (Male 5,575; Female 6,358) match the local frequencies.", "DEMO_L"),
    "ethnicity": ("RIDRETH3", "supported_by_labels_and_counts", "Official six-category labels and marginal counts match the local frequencies.", "DEMO_L"),
    "education_level": ("DMDEDUC2", "supported_by_labels_and_counts", "Official adult education codes and non-missing code frequencies match; row-level source field is not retained.", "DEMO_L"),
    "poverty_income_ratio": ("INDFMPIR", "candidate", "Official demographic variable is the family income-to-poverty ratio; exact row linkage is unavailable.", "DEMO_L"),
    "bmi": ("BMXBMI", "candidate", "Official label is Body Mass Index; codebook says it is calculated from weight and height. Exact row linkage is unavailable.", "BMX_L"),
    "weight_kg": ("BMXWT", "candidate", "Official label is Weight (kg); local CSV does not preserve original field metadata.", "BMX_L"),
    "height_cm": ("BMXHT", "candidate", "Official label is Standing Height (cm); local CSV does not preserve original field metadata.", "BMX_L"),
    "bp_systolic": ("BPXOSY1 / BPXOSY2 / BPXOSY3 (possible source readings)", "unconfirmed_aggregate", "Official file has three systolic readings; local CSV has one value and no documented aggregation rule.", "BPXO_L"),
    "bp_diastolic": ("BPXODI1 / BPXODI2 / BPXODI3 (possible source readings)", "unconfirmed_aggregate", "Official file has three diastolic readings; local CSV has one value and no documented aggregation rule.", "BPXO_L"),
    "serum_creatinine": ("LBXSCR", "candidate", "Official biochemistry label is serum creatinine; source field and unit are not preserved in the exported CSV.", "BIOPRO_L"),
    "blood_urea_nitrogen": ("LBXSBU", "candidate", "Official biochemistry label is Blood Urea Nitrogen; source field and unit are not preserved.", "BIOPRO_L"),
    "albumin_serum": ("LBXSAL", "candidate", "Official biochemistry label is albumin, refrigerated serum; exact row linkage is unavailable.", "BIOPRO_L"),
    "phosphorus": ("LBXSPH", "candidate", "Official biochemistry label is phosphorus; exact row linkage is unavailable.", "BIOPRO_L"),
    "bicarbonate": ("LBXSC3SI", "candidate", "Official biochemistry codebook identifies bicarbonate (HCO3); local units/source field are not preserved.", "BIOPRO_L"),
    "calcium": ("LBXSCA", "candidate", "Official biochemistry label is total calcium; exact row linkage is unavailable.", "BIOPRO_L"),
    "uric_acid": ("LBXSUA", "candidate", "Official biochemistry label is uric acid; exact row linkage is unavailable.", "BIOPRO_L"),
    "urine_creatinine": ("URXUCR", "candidate", "Official urine lab label is creatinine, urine; exact row linkage is unavailable.", "ALB_CR_L"),
    "urine_albumin": ("URXUMA", "candidate", "Official urine lab label is albumin, urine; exact row linkage and output unit are not preserved.", "ALB_CR_L"),
    "albumin_creatinine_ratio": ("URDACT", "candidate", "Official codebook defines the urine albumin/creatinine ratio; the local column's exact derivation is not recorded.", "ALB_CR_L"),
    "diabetes_diagnosed": ("DIQ010", "supported_by_labels_and_counts", "Official question and response counts for Yes/No/Borderline/Don't know match local non-missing codes.", "DIQ_L"),
    "insulin_use": ("DIQ050", "supported_by_labels_and_counts", "Official label is Taking insulin now; Yes/No frequencies match the local file.", "DIQ_L"),
    "diabetes_pills": ("DIQ070", "supported_by_labels_and_counts", "Official label is taking diabetic pills; Yes/No/Don't know frequencies match the local file.", "DIQ_L"),
    "ever_smoked": ("SMQ020", "supported_by_labels_and_counts", "Official label is smoked at least 100 cigarettes in life; response frequencies match.", "SMQ_L"),
    "current_smoker": ("SMQ040", "supported_by_labels_and_counts", "Official label and Every day/Some days/Not at all frequencies match.", "SMQ_L"),
    "egfr": ("No direct source variable established", "unconfirmed_derived", "No source formula or direct eGFR field is documented in this project; do not infer an equation.", "BIOPRO_L"),
    "ckd_stage": ("No direct NHANES source variable established", "unconfirmed_derived", "Project files contain no stage-generation rule, threshold documentation, or source field name.", ""),
    "ckd_present": ("Project-derived from ckd_stage in existing code", "provisional_project_target", "The prior script rebuilds it after excluding Unknown; stage derivation is undocumented, so this is not a clinically validated target.", ""),
}

CODE_LABELS = {
    "diabetes_diagnosed": {
        1: "Yes",
        2: "No",
        3: "Borderline",
        7: "Refused",
        9: "Don't know",
    },
    "insulin_use": {1: "Yes", 2: "No", 7: "Refused", 9: "Don't know"},
    "diabetes_pills": {1: "Yes", 2: "No", 7: "Refused", 9: "Don't know"},
    "ever_smoked": {1: "Yes", 2: "No", 7: "Refused", 9: "Don't know"},
    "current_smoker": {
        1: "Every day",
        2: "Some days",
        3: "Not at all",
        7: "Refused",
        9: "Don't know",
    },
    "education_level": {
        1: "Less than 9th grade",
        2: "9th–11th grade (including 12th without diploma)",
        3: "High-school graduate/GED",
        4: "Some college or associate degree",
        5: "College graduate or above",
        7: "Refused",
        9: "Don't know",
    },
}

CONTINUOUS_COLUMNS = [
    "age",
    "poverty_income_ratio",
    "bmi",
    "weight_kg",
    "height_cm",
    "bp_systolic",
    "bp_diastolic",
    "serum_creatinine",
    "blood_urea_nitrogen",
    "albumin_serum",
    "phosphorus",
    "bicarbonate",
    "calcium",
    "uric_acid",
    "urine_creatinine",
    "urine_albumin",
    "albumin_creatinine_ratio",
    "egfr",
]

CATEGORICAL_COLUMNS = [
    "gender",
    "ethnicity",
    "education_level",
    "diabetes_diagnosed",
    "insulin_use",
    "diabetes_pills",
    "ever_smoked",
    "current_smoker",
]

REQUIRED_COLUMNS = {
    "participant_id",
    "ckd_stage",
    "ckd_present",
    *CONTINUOUS_COLUMNS,
    *CATEGORICAL_COLUMNS,
}


def _code_key(value: object) -> int | None:
    """Return a categorical survey code as an integer, or None for missing."""
    if pd.isna(value):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    return int(numeric) if numeric.is_integer() else None


def clean_dataset(source: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean an in-memory copy while preserving stage and analysis columns."""
    missing_columns = sorted(REQUIRED_COLUMNS - set(source.columns))
    if missing_columns:
        raise ValueError(f"Required source columns are missing: {missing_columns}")
    if source["ckd_stage"].isna().any():
        raise ValueError("ckd_stage has empty values; target meaning needs review.")

    unexpected_stages = set(source["ckd_stage"].astype(str)) - {
        *STAGE_ORDER,
        UNKNOWN_STAGE,
    }
    if unexpected_stages:
        raise ValueError(f"Unrecognized ckd_stage labels: {sorted(unexpected_stages)}")

    working = source.copy(deep=True)
    source_rows = len(working)
    exact_duplicates = int(working.duplicated().sum())
    if exact_duplicates:
        working = working.drop_duplicates().copy()

    duplicate_ids = int(working["participant_id"].duplicated().sum())
    if duplicate_ids:
        raise ValueError(
            "Repeated participant_id values remain after exact duplicate removal; "
            "do not choose a record without source guidance."
        )

    known = working["ckd_stage"].ne(UNKNOWN_STAGE)
    expected_target = working["ckd_stage"].ne(NO_CKD_STAGE).astype("int64")
    supplied_target = pd.to_numeric(working["ckd_present"], errors="coerce")
    target_mismatch_known = int((known & supplied_target.ne(expected_target)).sum())
    if target_mismatch_known:
        raise ValueError(
            "ckd_present conflicts with ckd_stage among known stages; "
            "the target definition requires a decision."
        )

    unknown_rows = int((~known).sum())
    source_target_unknown_positive = int(
        ((~known) & supplied_target.eq(1)).sum()
    )

    # Only documented refused / don't-know codes are converted to missing.
    # Original numeric response codes and the 'Borderline' response are retained.
    for column in CODE_LABELS:
        values = pd.to_numeric(working[column], errors="coerce")
        working[column] = values.mask(values.isin([7, 9]))

    cleaned = working.loc[known].copy()
    cleaned["ckd_present"] = (
        cleaned["ckd_stage"].ne(NO_CKD_STAGE).astype("int64")
    )
    audit = {
        "source_rows": source_rows,
        "exact_duplicates_removed": exact_duplicates,
        "rows_after_exact_duplicate_check": len(working),
        "duplicate_participant_ids": duplicate_ids,
        "unknown_stage_rows_excluded": unknown_rows,
        "unknown_rows_with_source_target_1": source_target_unknown_positive,
        "known_stage_target_mismatches": target_mismatch_known,
        "cleaned_rows": len(cleaned),
        "source_columns": len(source.columns),
        "cleaned_columns": len(cleaned.columns),
    }
    return cleaned, audit


def _label_value(column: str, value: object) -> str:
    if pd.isna(value):
        return "Missing / skip (see skip-pattern audit)"
    code = _code_key(value)
    if code is not None and column in CODE_LABELS:
        return CODE_LABELS[column].get(code, f"Unmapped code {code}")
    return str(value)


def _write_csv(frame: pd.DataFrame, name: str) -> None:
    frame.to_csv(OUTPUT_DIR / name, index=False)


def _build_codebook_audit(source: pd.DataFrame, cleaned: pd.DataFrame) -> pd.DataFrame:
    records = []
    known_mask = source["ckd_stage"].ne(UNKNOWN_STAGE)
    for column, mapping in CODE_LABELS.items():
        values = pd.to_numeric(source[column], errors="coerce")
        for code, label in mapping.items():
            records.append(
                {
                    "column": column,
                    "code": code,
                    "documented_meaning": label,
                    "count_source_before_unknown_exclusion": int(values.eq(code).sum()),
                    "count_known_stage_before_code_conversion": int(
                        values[known_mask].eq(code).sum()
                    ),
                    "count_cleaned_after_code_conversion": int(
                        pd.to_numeric(cleaned[column], errors="coerce").eq(code).sum()
                    ),
                    "converted_to_missing": code in (7, 9),
                    "official_codebook": CODEBOOK_URLS[column],
                }
            )
    return pd.DataFrame(records)


def _build_nhanes_crosswalk(columns: list[str]) -> pd.DataFrame:
    records = []
    for column in columns:
        candidate, status, evidence, file_name = NHANES_CROSSWALK.get(
            column,
            (
                "No mapping established",
                "unconfirmed",
                "No verified official counterpart is documented for this local column.",
                "",
            ),
        )
        records.append(
            {
                "readable_column": column,
                "candidate_NHANES_variable": candidate,
                "mapping_status": status,
                "evidence_and_limit": evidence,
                "official_file": file_name or "No verified source",
                "official_codebook_url": NHANES_FILE_URLS.get(file_name, ""),
            }
        )
    return pd.DataFrame(records)


def _skip_pattern_audit(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    records = []
    crosstabs = []

    age = pd.to_numeric(df["age"], errors="coerce")
    diabetes = pd.to_numeric(df["diabetes_diagnosed"], errors="coerce")
    ever = pd.to_numeric(df["ever_smoked"], errors="coerce")
    def partition(variable: str, categories: list[tuple[str, pd.Series]]) -> None:
        masks = [
            mask.fillna(False).astype(bool).rename(status)
            for status, mask in categories
        ]
        coverage = pd.concat(masks, axis=1).sum(axis=1)
        if not coverage.eq(1).all():
            raise ValueError(f"{variable} skip-pattern categories are not a disjoint, complete partition.")
        total = len(df)
        for status, mask in zip((status for status, _ in categories), masks):
            count = int(mask.sum())
            records.append(
                {
                    "variable": variable,
                    "status": status,
                    "count": count,
                    "total_rows": total,
                    "percent": round(count / total * 100, 4) if total else 0.0,
                }
            )

    def response(column: str) -> pd.Series:
        return df[column].notna()

    age_missing = age.isna()
    age_under_one = age.lt(1).fillna(False)
    age_at_least_one = age.ge(1).fillna(False)
    diagnosis_missing = diabetes.isna()
    diagnosis_yes = diabetes.eq(1)
    diagnosis_not_yes = diabetes.isin([2, 3])
    diagnosis_other = ~(diagnosis_missing | diagnosis_yes | diagnosis_not_yes)
    ever_missing = ever.isna()
    ever_yes = ever.eq(1)
    ever_no = ever.eq(2)
    ever_other = ~(ever_missing | ever_yes | ever_no)

    diag_answered = response("diabetes_diagnosed")
    partition(
        "diabetes_diagnosed",
        [
            ("Eligibility unknown (age missing)", age_missing),
            ("Not applicable by documented age rule (<1)", ~age_missing & age_under_one & ~diag_answered),
            ("Unexpected response below documented age", ~age_missing & age_under_one & diag_answered),
            ("Missing response among age-eligible (>=1)", age_at_least_one & ~diag_answered),
            ("Answered among age-eligible (>=1)", age_at_least_one & diag_answered),
        ],
    )

    ever_answered = response("ever_smoked")
    age_under_18 = age.lt(18).fillna(False)
    age_at_least_18 = age.ge(18).fillna(False)
    partition(
        "ever_smoked",
        [
            ("Eligibility unknown (age missing)", age_missing),
            ("Not applicable by documented age rule (<18)", ~age_missing & age_under_18 & ~ever_answered),
            ("Unexpected response below documented age", ~age_missing & age_under_18 & ever_answered),
            ("Missing response among age-eligible (>=18)", age_at_least_18 & ~ever_answered),
            ("Answered among age-eligible (>=18)", age_at_least_18 & ever_answered),
        ],
    )

    insulin_answered = response("insulin_use")
    partition(
        "insulin_use",
        [
            ("Eligibility unknown (age missing)", age_missing),
            ("Not applicable by documented age rule (<1)", ~age_missing & age_under_one & ~insulin_answered),
            ("Unexpected response below documented age", ~age_missing & age_under_one & insulin_answered),
            ("Eligibility unknown (diagnosis missing)", age_at_least_one & diagnosis_missing),
            ("Eligibility unknown (unrecognized diagnosis code)", age_at_least_one & diagnosis_other),
            ("Not asked by documented skip pattern (diagnosis is No/Borderline)", age_at_least_one & diagnosis_not_yes & ~insulin_answered),
            ("Response observed despite documented skip pattern", age_at_least_one & diagnosis_not_yes & insulin_answered),
            ("Missing response among diagnosed-Yes eligible group", age_at_least_one & diagnosis_yes & ~insulin_answered),
            ("Answered among diagnosed-Yes eligible group", age_at_least_one & diagnosis_yes & insulin_answered),
        ],
    )

    current_answered = response("current_smoker")
    age_at_least_18_ever_missing = age_at_least_18 & ever_missing
    partition(
        "current_smoker",
        [
            ("Eligibility unknown (age missing)", age_missing),
            ("Not applicable by documented age rule (<18)", ~age_missing & age_under_18 & ~current_answered),
            ("Unexpected response below documented age", ~age_missing & age_under_18 & current_answered),
            ("Eligibility unknown (ever_smoked missing)", age_at_least_18_ever_missing),
            ("Eligibility unknown (unrecognized ever_smoked code)", age_at_least_18 & ever_other),
            ("Not asked by documented skip pattern (ever_smoked = No)", age_at_least_18 & ever_no & ~current_answered),
            ("Response observed despite documented skip pattern", age_at_least_18 & ever_no & current_answered),
            ("Missing response among ever-smoked eligible group", age_at_least_18 & ever_yes & ~current_answered),
            ("Answered among ever-smoked eligible group", age_at_least_18 & ever_yes & current_answered),
        ],
    )

    education_answered = response("education_level")
    age_under_20 = age.lt(20).fillna(False)
    age_at_least_20 = age.ge(20).fillna(False)
    partition(
        "education_level",
        [
            ("Eligibility unknown (age missing)", age_missing),
            ("Not applicable by codebook age rule (<20)", ~age_missing & age_under_20 & ~education_answered),
            ("Response observed below codebook age rule", ~age_missing & age_under_20 & education_answered),
            ("Missing response among age-eligible adults (>=20)", age_at_least_20 & ~education_answered),
            ("Answered among age-eligible adults (>=20)", age_at_least_20 & education_answered),
        ],
    )

    # DIQ070 eligibility also depends on prediabetes (DIQ160), which is absent
    # from this local file. Missing condition data must never be treated as N/A.
    pills_answered = response("diabetes_pills")
    age_at_least_one_diagnosis_yes = age_at_least_one & diagnosis_yes
    age_at_least_one_diagnosis_borderline = age_at_least_one & diabetes.eq(3)
    age_at_least_one_diagnosis_no = age_at_least_one & diabetes.eq(2)
    age_at_least_one_diagnosis_missing = age_at_least_one & diagnosis_missing
    age_at_least_one_diagnosis_other = age_at_least_one & diagnosis_other
    known_pills_eligible = age_at_least_one_diagnosis_yes | age_at_least_one_diagnosis_borderline
    pills_eligibility_unknown = (
        age_at_least_one_diagnosis_no
        | age_at_least_one_diagnosis_missing
        | age_at_least_one_diagnosis_other
    )
    partition(
        "diabetes_pills",
        [
            ("Eligibility unknown (age missing)", age_missing),
            ("Not applicable by documented age rule (<1)", ~age_missing & age_under_one & ~pills_answered),
            ("Unexpected response below documented age", ~age_missing & age_under_one & pills_answered),
            ("Missing response among known eligible (Yes/Borderline)", known_pills_eligible & ~pills_answered),
            ("Answered among known eligible (Yes/Borderline)", known_pills_eligible & pills_answered),
            ("Eligibility unknown (prediabetes/diagnosis condition not established)", pills_eligibility_unknown & ~pills_answered),
            ("Response observed while eligibility is unknown", pills_eligibility_unknown & pills_answered),
        ],
    )

    crosswalks = {
        "insulin_use": "diabetes_diagnosed",
        "diabetes_pills": "diabetes_diagnosed",
        "current_smoker": "ever_smoked",
    }
    for response_column, condition_column in crosswalks.items():
        response_labels = df[response_column].map(
            lambda value: _label_value(response_column, value)
        )
        condition_labels = df[condition_column].map(
            lambda value: _label_value(condition_column, value)
        )
        table = (
            pd.crosstab(condition_labels, response_labels, dropna=False)
            .rename_axis(index="condition_response", columns="item_response")
            .stack(future_stack=True)
            .rename("count")
            .reset_index()
        )
        table.insert(0, "response_variable", response_column)
        crosstabs.append(table)

    return pd.DataFrame(records), pd.concat(crosstabs, ignore_index=True)


def _skip_aware_category_rates(df: pd.DataFrame) -> pd.DataFrame:
    """Keep structural skips separate from item missingness in analysis tables."""
    age = pd.to_numeric(df["age"], errors="coerce")
    diagnosis = pd.to_numeric(df["diabetes_diagnosed"], errors="coerce")
    ever = pd.to_numeric(df["ever_smoked"], errors="coerce")
    rows = []

    def category_for(column: str, position: int, value: object) -> str:
        person_age = age.iloc[position]
        if pd.isna(person_age):
            if pd.isna(value):
                return "Eligibility unclear (age missing)"
            return f"Eligibility unclear (age missing); response observed: {_label_value(column, value)}"
        if column == "diabetes_diagnosed":
            if person_age < 1:
                return "Not applicable (under age 1)" if pd.isna(value) else "Observed response below age eligibility"
            if pd.isna(value):
                return "Missing response among age-eligible"
        elif column == "education_level":
            if person_age < 20:
                return "Not applicable (under age 20)" if pd.isna(value) else "Observed response below eligible age"
            if pd.isna(value):
                return "Missing response among eligible adults"
        elif column == "insulin_use":
            if person_age < 1:
                return "Not applicable (under age 1)" if pd.isna(value) else "Observed response below age eligibility"
            if pd.isna(diagnosis.iloc[position]):
                return "Eligibility unclear (diagnosis missing)" if pd.isna(value) else "Observed response; diagnosis eligibility unclear"
            if diagnosis.iloc[position] != 1:
                return "Not asked (diagnosis was not Yes)" if pd.isna(value) else "Observed response despite documented skip"
            if pd.isna(value):
                return "Missing response among eligible"
        elif column == "current_smoker":
            if person_age < 18:
                return "Not applicable (under age 18)" if pd.isna(value) else "Observed response below eligible age"
            if pd.isna(ever.iloc[position]):
                return "Eligibility unclear (ever_smoked missing)" if pd.isna(value) else "Observed response; ever_smoked eligibility unclear"
            if ever.iloc[position] != 1:
                return "Not asked by smoking skip pattern" if pd.isna(value) else "Observed response despite documented skip"
            if pd.isna(value):
                return "Missing response among eligible"
        elif column == "ever_smoked":
            if person_age < 18:
                return "Not applicable (under age 18)" if pd.isna(value) else "Observed response below eligible age"
            if pd.isna(value):
                return "Missing response among eligible adults"
        elif column == "diabetes_pills":
            if person_age < 1:
                return "Not applicable (under age 1)" if pd.isna(value) else "Observed response below age eligibility"
            if diagnosis.iloc[position] in (1, 3):
                if pd.isna(value):
                    return "Missing response among known eligible group"
                return _label_value(column, value)
            if pd.isna(value):
                return "Missing / eligibility unresolved (prediabetes absent)"
            return "Observed response; eligibility unresolved (prediabetes absent): " + _label_value(column, value)
        return _label_value(column, value)

    for column in CATEGORICAL_COLUMNS:
        labels = [
            category_for(column, position, value)
            for position, value in enumerate(df[column].tolist())
        ]
        grouped = (
            pd.DataFrame(
                {
                    "ckd_present": df["ckd_present"].to_numpy(),
                    "category": labels,
                }
            )
            .groupby(["ckd_present", "category"], dropna=False)
            .size()
            .rename("count")
            .reset_index()
        )
        totals = df["ckd_present"].value_counts()
        grouped["target_group_n"] = grouped["ckd_present"].map(totals)
        grouped["within_target_percent"] = (
            grouped["count"] / grouped["target_group_n"] * 100
        ).round(4)
        grouped.insert(0, "column", column)
        rows.append(grouped)
    return pd.concat(rows, ignore_index=True)


def _make_charts(df: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    target_order = [0, 1]
    target_labels = {
        0: "0 = No CKD stage label",
        1: "1 = CKD stage label (provisional)",
    }

    fig, ax = plt.subplots(figsize=(7.5, 5))
    sns.countplot(data=df, x="ckd_present", order=target_order, ax=ax, color="#4472C4")
    ax.set_xticks(target_order, labels=[target_labels[x] for x in target_order])
    ax.set_title("Provisional target from unverified ckd_stage labels")
    ax.set_xlabel("Project label only; not a clinically verified target")
    ax.set_ylabel("Participants")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "target_distribution.png", dpi=160)
    plt.close(fig)

    stage_counts = (
        df["ckd_stage"]
        .value_counts()
        .reindex(STAGE_ORDER)
        .dropna()
        .sort_values()
    )
    fig, ax = plt.subplots(figsize=(10, 5.5))
    stage_counts.plot(kind="barh", ax=ax, color="#4472C4")
    ax.set_title("Known CKD stage counts (Unknown excluded)")
    ax.set_xlabel("Participants")
    ax.set_ylabel("Source stage label")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "stage_distribution.png", dpi=160)
    plt.close(fig)

    missing = df.isna().sum().sort_values(ascending=True).tail(15)
    missing_pct = (missing / len(df) * 100).round(1)
    fig, ax = plt.subplots(figsize=(10, 7))
    bars = ax.barh(missing.index, missing.values, color="#ED7D31")
    ax.set_title("Missing cells (may include structural skips; see skip audit)")
    ax.set_xlabel("Missing values")
    ax.set_ylabel("Column")
    ax.set_xlim(0, max(missing.values) * 1.12 if len(missing) else 1)
    for bar, pct in zip(bars, missing_pct.loc[missing.index]):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, f"  {pct}%", va="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "missingness_top15.png", dpi=160)
    plt.close(fig)

    distribution_columns = {
        "age": ("Age distribution", "age_distribution.png"),
        "bmi": ("BMI distribution", "bmi_distribution.png"),
        "blood_urea_nitrogen": ("Blood urea nitrogen distribution", "bun_distribution.png"),
    }
    for column, (title, filename) in distribution_columns.items():
        values = pd.to_numeric(df[column], errors="coerce").dropna()
        fig, ax = plt.subplots(figsize=(8, 5))
        sns.histplot(values, bins=35, color="#4472C4", ax=ax)
        ax.set_title(title)
        ax.set_xlabel(column)
        ax.set_ylabel("Participants")
        fig.tight_layout()
        fig.savefig(CHART_DIR / filename, dpi=160)
        plt.close(fig)

    albumin = pd.to_numeric(df["urine_albumin"], errors="coerce").dropna()
    if albumin.lt(0).any():
        raise ValueError("Negative urine_albumin values cannot be shown on a log1p chart.")
    display_cap = float(albumin.quantile(0.95)) if not albumin.empty else None
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(albumin.clip(upper=display_cap), bins=35, color="#70AD47", ax=ax)
    ax.set_title("Urine albumin distribution (display clipped at its 95th percentile)")
    ax.set_xlabel("urine_albumin; upper tail clipped for readability")
    ax.set_ylabel("Participants")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "urine_albumin_distribution.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(np.log1p(albumin), bins=35, color="#70AD47", ax=ax)
    ax.set_title("Urine albumin distribution on log1p scale")
    ax.set_xlabel("log(1 + urine_albumin); display only, source data unchanged")
    ax.set_ylabel("Participants")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "urine_albumin_log1p.png", dpi=160)
    plt.close(fig)

    relationship_columns = [
        ("age", "Age by target", "age_vs_target.png", False),
        ("bmi", "BMI by target", "bmi_vs_target.png", False),
        ("blood_urea_nitrogen", "Blood urea nitrogen by target", "bun_vs_target.png", False),
        ("urine_albumin", "Urine albumin by target (log1p display)", "urine_albumin_vs_target.png", True),
    ]
    for column, title, filename, use_log in relationship_columns:
        plot_data = df[["ckd_present", column]].copy()
        plot_data[column] = pd.to_numeric(plot_data[column], errors="coerce")
        plot_data = plot_data.dropna()
        if use_log:
            if plot_data[column].lt(0).any():
                raise ValueError(f"Negative {column} values cannot be shown on a log1p chart.")
            plot_data[column] = np.log1p(plot_data[column])
        fig, ax = plt.subplots(figsize=(7.5, 5))
        sns.boxplot(data=plot_data, x="ckd_present", y=column, order=target_order, showfliers=False, ax=ax)
        ax.set_xticks(target_order, labels=[target_labels[x] for x in target_order])
        ax.set_title(title + " (boxplot; outlier markers hidden for legibility)")
        ax.set_xlabel("Provisional target from unverified ckd_stage labels")
        ax.set_ylabel("log(1 + urine_albumin)" if use_log else column)
        fig.tight_layout()
        fig.savefig(CHART_DIR / filename, dpi=160)
        plt.close(fig)

    corr_columns = [column for column in CONTINUOUS_COLUMNS if column in df]
    corr = df[corr_columns + ["ckd_present"]].corr(min_periods=2)
    fig, ax = plt.subplots(figsize=(14, 11))
    sns.heatmap(
        corr,
        cmap="vlag",
        center=0,
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.25,
        cbar_kws={"label": "Pearson correlation"},
        ax=ax,
    )
    ax.set_title("Exploratory numeric correlation (pairwise available data)")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "correlation_heatmap.png", dpi=160)
    plt.close(fig)


def _write_phase_report(
    cleaned: pd.DataFrame,
    audit: dict[str, int],
    missing_before: pd.DataFrame,
    missing_after: pd.DataFrame,
    unknown_missing: pd.DataFrame,
    code_audit: pd.DataFrame,
    numeric_by_target: pd.DataFrame,
    correlations: pd.DataFrame,
    skewness: pd.DataFrame,
    outliers: pd.DataFrame,
    skip_aware_rates: pd.DataFrame,
    range_checks: pd.DataFrame,
    crosswalk: pd.DataFrame,
) -> None:
    target_counts = cleaned["ckd_present"].value_counts().reindex([0, 1], fill_value=0)
    target_pct = (target_counts / len(cleaned) * 100).round(2)
    unknown_pct = audit["unknown_stage_rows_excluded"] / audit["source_rows"] * 100
    per_code = code_audit.loc[code_audit["code"].isin([7, 9])]
    code_lines = []
    for column, part in per_code.groupby("column", sort=False):
        refused = int(part.loc[part["code"].eq(7), "count_source_before_unknown_exclusion"].sum())
        dont_know = int(part.loc[part["code"].eq(9), "count_source_before_unknown_exclusion"].sum())
        code_lines.append(f"| `{column}` | {refused} | {dont_know} | {refused + dont_know} |")

    missing_high = missing_after.sort_values("missing_percent", ascending=False).head(8)
    missing_lines = [
        f"| `{row.column}` | {int(row.missing_count)} | {row.missing_percent:.2f}% |"
        for row in missing_high.itertuples()
    ]
    unknown_lines = [
        f"| `{row.column}` | {int(row.missing_count)} / {int(row.rows)} |"
        for row in unknown_missing.itertuples()
    ]
    numeric_by_target = numeric_by_target.set_index("ckd_present")
    key_numeric_rows = []
    for column in ("age", "bmi", "blood_urea_nitrogen", "urine_albumin"):
        key_numeric_rows.append(
            "| `{}` | {:,} / {:,} | {:.2f} / {:.2f} | {:.2f} / {:.2f} |".format(
                column,
                int(numeric_by_target.loc[0, f"{column}_count"]),
                int(numeric_by_target.loc[1, f"{column}_count"]),
                numeric_by_target.loc[0, f"{column}_mean"],
                numeric_by_target.loc[1, f"{column}_mean"],
                numeric_by_target.loc[0, f"{column}_median"],
                numeric_by_target.loc[1, f"{column}_median"],
            )
        )
    top_correlations = correlations.sort_values("abs_correlation", ascending=False).head(5)
    correlation_lines = [
        f"| `{row.column}` | {row.pearson_with_ckd_present:.3f} | {int(row.n_non_missing):,} |"
        for row in top_correlations.itertuples()
    ]
    top_skew = skewness.assign(abs_skew=skewness["skewness"].abs()).sort_values(
        "abs_skew", ascending=False
    ).head(4)
    skew_lines = [
        f"| `{row.column}` | {row.skewness:.2f} |"
        for row in top_skew.itertuples()
    ]
    top_outliers = outliers.sort_values(
        "outlier_percent_non_missing", ascending=False
    ).head(4)
    outlier_lines = [
        f"| `{row.column}` | {int(row.outlier_count_not_removed):,} / {int(row.n_non_missing):,} "
        f"| {row.outlier_percent_non_missing:.2f}% |"
        for row in top_outliers.itertuples()
    ]
    categorical_lines = []
    for column in ("diabetes_diagnosed", "ever_smoked"):
        selected = skip_aware_rates.loc[skip_aware_rates["column"].eq(column)]
        for row in selected.itertuples():
            categorical_lines.append(
                f"| `{column}` | {int(row.ckd_present)} | {row.category} | "
                f"{int(row.count):,} | {row.within_target_percent:.2f}% |"
            )
    negative_cells = int(range_checks["negative_count"].sum())
    range_note = (
        "لم تُرصد قيم سالبة في المتغيرات المستمرة بعد التنظيف."
        if negative_cells == 0
        else f"رُصدت {negative_cells:,} قيمة سالبة في المتغيرات المستمرة؛ لم تُحذف."
    )
    crosswalk_lines = [
        "| `{}` | `{}` | `{}` | {} |".format(
            row.readable_column,
            row.candidate_NHANES_variable,
            row.mapping_status,
            row.official_file,
        )
        for row in crosswalk.itertuples()
    ]
    unresolved_crosswalk = [
        row.readable_column
        for row in crosswalk.itertuples()
        if str(row.mapping_status).startswith(("unconfirmed", "provisional"))
    ]

    content = f"""# تقرير المرحلة الأولى: مراجعة البيانات وتنظيفها وEDA

> نطاق هذا التقرير هو **المرحلة الأولى فقط**. لا يوجد تقسيم تدريب/اختبار، ولا تعويض للقيم الناقصة، ولا ترميز/تحجيم للميزات، ولا تدريب أو تقييم نماذج، ولا تطبيق أو تقرير نهائي.

## 1) ما تم فحصه والقرار

- ملف المصدر: `data/CKD_NHANES_2021_2023.csv` — {audit['source_rows']:,} صفًا × {audit['source_columns']} عمودًا.
- بصمة SHA-256 للمصدر عند التشغيل: `{hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()}`؛ لم يُكتب عليه.
- ملف الكود الموجود كان يكرر الفحوص، يستخدم `plt.show()` في جزء من الرسوم، ويكتب فوق ملف cleaned السابق. استبدلنا هذا المسار بتشغيل واحد منظم؛ النسخة السابقة لم تُحذف.
- لا يوجد في المجلد قاموس بيانات أو ملف يشرح طريقة اشتقاق `ckd_stage` من القياسات. قاعدة target القديمة حُفظت كما هي لهذا التدقيق فقط؛ **`ckd_present` هدف وصفي مؤقت غير متحقق طبيًا، وليس هدفًا معتمدًا للتدريب**.
- لا تنتقل للمرحلة الثانية قبل أن يزوّد صاحب المشروع مصدرًا/كودًا يشرح اشتقاق `ckd_stage` ويعتمد تعريف target. لم نخترع عتبات أو طريقة طبية بديلة.
- ملف `nhanes_column_crosswalk.csv` يربط كل اسم محلي بمقابل NHANES مرشح ومصدره، ويميّز المطابقة المدعومة من المطابقة غير المؤكدة. أسماء الأعمدة الأصلية غير موجودة في CSV المحلي؛ لذلك لا ندّعي التحقق الصفّي حتى عندما تتطابق الأوصاف أو التوزيعات.

### Crosswalk الأعمدة ومصادر المطابقة

التفاصيل وحدود المطابقة ورابط الدليل الرسمي لكل عمود في [`nhanes_column_crosswalk.csv`](nhanes_column_crosswalk.csv). أهم أعمدة لم يثبت مصدرها/اشتقاقها: {", ".join(f"`{column}`" for column in unresolved_crosswalk)}. الحالة `candidate` تعني أن وصف NHANES يطابق المعنى، لكنها لا تثبت provenance صفّيًا.

| الاسم المقروء | متغير NHANES المرشح | حالة المطابقة | ملف NHANES |
|---|---|---|---|
{chr(10).join(crosswalk_lines)}

## 2) الحسابات قبل وبعد

| البند | العدد |
|---|---:|
| صفوف المصدر | {audit['source_rows']:,} |
| أعمدة المصدر | {audit['source_columns']} |
| صفوف `ckd_stage = Unknown` المستبعدة من تحليل الهدف | {audit['unknown_stage_rows_excluded']:,} ({unknown_pct:.2f}% من المصدر) |
| صفوف المرحلة المعروفة بعد التنظيف | {audit['cleaned_rows']:,} |
| أعمدة ملف التنظيف (بما فيها target وقياسات التحليل) | {audit['cleaned_columns']} |
| تكرارات الصف الكامل التي أزيلت | {audit['exact_duplicates_removed']:,} |
| participant_id مكرر بعد إزالة الصف الكامل المتطابق | {audit['duplicate_participant_ids']:,} |
| Unknown وكان `ckd_present=1` في المصدر | {audit['unknown_rows_with_source_target_1']:,} |
| تعارض target/المرحلة ضمن الصفوف المعروفة | {audit['known_stage_target_mismatches']:,} |

لأغراض التدقيق الوصفي فقط، أُعيد حساب target من المرحلة المعروفة وفق القاعدة الحالية: `No CKD → 0`، وأي فئة `Stage ... → 1`. لم تُعامل `Unknown` كمرض؛ أزيلت من هذا التحليل. **هذه القاعدة مؤقتة وغير متحققة طبيًا لأن طريقة اشتقاق `ckd_stage` غير موثقة؛ لا تعتمد target ولا تبدأ المرحلة الثانية قبل تأكيد المصدر.**

### توزيع target بعد الاستبعاد

| target | المعنى بحسب تسمية المرحلة | العدد | النسبة |
|---:|---|---:|---:|
| 0 | No CKD stage label (source label) | {int(target_counts.loc[0]):,} | {target_pct.loc[0]:.2f}% |
| 1 | وجود تسمية CKD stage (مؤقتة) | {int(target_counts.loc[1]):,} | {target_pct.loc[1]:.2f}% |

توزيع المراحل والهدف متاح أيضًا في `stage_counts.csv` و`target_counts.csv`.

### ما الذي نعرفه عن Unknown؟

لا يوجد حقل يشرح سبب `Unknown` لكل شخص. الجدول التالي يبيّن فقط عدد الخانات الفارغة في الأعمدة المختارة بين سجلات Unknown؛ لا يثبت أن سبب كل حالة هو نقص القياس.

| العمود | خانات فارغة / صفوف Unknown |
|---|---:|
{chr(10).join(unknown_lines)}

## 3) التكرار، الأكواد، وmissing

- التكرارات الكاملة: {audit['exact_duplicates_removed']}; تكرار `participant_id`: {audit['duplicate_participant_ids']}. لم يُحذف أي شخص بناء على تشابه جزئي.
- تم تحويل رفض (7) و«لا أعرف» (9) إلى missing في الأعمدة التي يجيز فيها دليل السؤال ذلك. لم تُحوّل إجابة diabetes `3 = Borderline` إلى missing، ولم تُحوّل أي قيمة أخرى.
- الأعداد المصدرية التي حُولت:

| العمود | رفض (7) | لا أعرف (9) | المجموع |
|---|---:|---:|---:|
{chr(10).join(code_lines)}

التفسير التفصيلي لكل كود وعدده قبل/بعد استبعاد Unknown موجود في `response_code_interpretations.csv`. ملف CSV المنظف يحتفظ بالقيم الأصلية 1/2/3/4/5 كما هي، ويحتفظ بكل الأعمدة التحليلية؛ فقط 7 و9 أصبحت missing.

أعلى نسب missing بعد استبعاد Unknown:

| العمود | العدد | النسبة |
|---|---:|---:|
{chr(10).join(missing_lines)}

إجمالي الخلايا الفارغة بالمصدر {int(missing_before["missing_count"].sum()):,}، وبعد الاستبعاد وتحويل أكواد الرفض/لا أعرف {int(missing_after["missing_count"].sum()):,}. `missing_values_before.csv` و`missing_values_after.csv` يحتويان كل الأعمدة. القيم الفارغة تظل missing؛ لم يُجرَ تعويض. تفصيل skip pattern موجود في `skip_pattern_audit.csv` و`skip_pattern_crosstabs.csv`:

- insulin_use: الدليل يقول إن سؤال الإنسولين موجه لمن أُبلغوا بتشخيص السكري؛ الخانات خارج المجموعة المؤهلة مفصولة تحليليًا عن missing بين المؤهلين.
- current_smoker وever_smoked: التصنيفات في التدقيق متنافية وشاملة. إذا كان شرط الفرع missing تُسجل «أهلية غير معروفة»، ولا تُحسب كأنها «لم يُسأل»؛ تُفصل عن عدم الانطباق وعن missing الحقيقي بعد ثبوت الأهلية.
- diabetes_diagnosed: العمر المفقود يجعل الأهلية غير معروفة؛ الاستجابة المفقودة مع عمر مؤهل تُعد missing، وليس skip مفترضًا.
- education_level: السؤال للبالغين 20 سنة فأكثر؛ القيم الفارغة دون 20 سنة هي غير منطبقة، وتُفصل عن missing لدى البالغين في التدقيق.
- diabetes_pills: المصدر لا يتضمن متغير prediabetes الذي يدخل في أهلية السؤال. لذلك تبقى أهلية بعض الصفوف غير معروفة، ولا نصفها «لم يُسأل»؛ ولا نُخمن أهلية كل شخص.
- `categorical_within_target_skip_aware.csv` يفصل «غير منطبق/لم يُسأل» عن missing الرد قدر ما تسمح به المتغيرات الموجودة؛ حالة حبوب السكري تظل «أهلية غير محسومة» عند غياب معلومة prediabetes.

## 4) EDA والرسوم

جميع الجداول العددية محفوظة CSV في `outputs/stage1_qa_followup/`. الرسوم محفوظة PNG في `outputs/stage1_qa_followup/charts/` ولا تستدعي نافذة عرض:

- `target_distribution.png` و`stage_distribution.png`: التوازن والفئات.
- `missingness_top15.png`: أكثر الأعمدة missing بعد التنظيف.
- توزيعات age وBMI وblood urea nitrogen وurine albumin.
- `urine_albumin_log1p.png`: عرض log1p لتسهيل قراءة الذيل الطويل فقط؛ لا يتغير ملف البيانات.
- رسوم علاقة القياسات الأربعة بالهدف عبر boxplots؛ أُخفيت نقاط outlier بصريًا في الرسم فقط، ولم تُحذف من البيانات.
- `correlation_heatmap.png`: ارتباط Pearson استكشافي بالأزواج المتاحة.

الجداول المتاحة: `dataset_overview.csv`، `descriptive_statistics.csv`، `numeric_by_target.csv` (count/mean/median/std/min/max)، `categorical_within_target.csv`، `categorical_within_target_skip_aware.csv`، `correlations_with_target.csv`، `skewness.csv`، `iqr_outliers.csv`، `numeric_range_checks.csv`، وملفات target/missing/stage/skip-pattern أعلاه.

### أرقام ملحوظة من EDA

| القياس | عدد القيم غير الفارغة (target 0 / 1) | المتوسط (0 / 1) | الوسيط (0 / 1) |
|---|---:|---:|---:|
{chr(10).join(key_numeric_rows)}

هذه مقارنة وصفية داخل السجلات المعروفة فقط. مثلًا، urine_albumin متوسطه يتأثر بذيل طويل؛ الوسيط أقل بكثير من المتوسط، لذلك ما نعتمدش على المتوسط وحده ولا نعتبر الفرق سببًا.

أعلى ارتباطات Pearson مع target:

| العمود | الارتباط | عدد القيم المتاحة |
|---|---:|---:|
{chr(10).join(correlation_lines)}

الارتباطات تشمل قياسات ممنوعة من التدريب وقد تكون مرتبطة ببناء target؛ معروضة للتحقق الوصفي فقط، وليست ادعاء أداء أو علاقة سببية.

أعلى قيم skew:

| العمود | skew |
|---|---:|
{chr(10).join(skew_lines)}

تقدير IQR للأطراف البعيدة (لا حذف):

| العمود | عدد / غير فارغ | النسبة |
|---|---:|---:|
{chr(10).join(outlier_lines)}

نسب فئات مختارة داخل كل مجموعة target:

| العمود | target | الفئة | العدد | نسبة المجموعة |
|---|---:|---|---:|---:|
{chr(10).join(categorical_lines)}

## 5) منع التسرب وحدود التفسير

`CKD_Cleaned_Stage1.csv` يحتفظ عمدًا بـ`participant_id`, `ckd_stage`, `ckd_present`, `egfr`, `serum_creatinine`, `albumin_creatinine_ratio`, `urine_albumin`, و`urine_creatinine` لأغراض التدقيق والتحليل. هذه الأعمدة **ممنوعة من أي تدريب لاحق مبدئيًا**: الهدف/المرحلة أو معرّف شخص، أو قياسات تدخل مباشرة أو قد ترتبط مباشرة باشتقاق eGFR/ACR والمرحلة. لا توجد قائمة ميزات تدريب في هذا التنفيذ. يلزم تثبيت تعريف المرحلة مع المشرف قبل اعتماد قائمة نهائية للمرحلة الثانية.

- التحليل وصفي لا سببي؛ الارتباط لا يثبت أن عاملًا سبب CKD.
- صفوف Unknown كثيرة ({audit['unknown_stage_rows_excluded']:,})، وقد يسبب الاستبعاد تحيزًا في العينة؛ لا تُعمم النسب كأنها انتشار سكاني.
- ملف المصدر لا يحتوي أوزان/تصميم العينة اللازمة لتقدير NHANES السكاني؛ النتائج غير موزونة.
- الداتا مقطعية، ولا توثق مدة استمرار الحالة؛ لا ندّعي تشخيصًا طبيًا أو chronicity.
- القيم المتطرفة حُصرت بقاعدة IQR ولم تُحذف. هذا فحص إحصائي لا حكم طبي على صلاحية القياس.
- فحص القيم السالبة: {range_note} راجع `numeric_range_checks.csv`؛ فحص عام فقط وليس تحققًا من الحدود الطبية.
- ملفات المصدر لا توضح وحدات القياس أو خوارزمية اشتقاق `ckd_stage`؛ لا نفسر الحدود طبيًا.

## 6) مرجع الأكواد والقرارات للمشرف

| السؤال | القرار الحالي | البديل المرفوض | سبب الاختيار | الخطر | سؤال المعيد/الإجابة بجملة |
|---|---|---|---|---|---|
| هل `Unknown` يساوي target=1؟ | استبعاده من التحليل الوصفي، مع إبقاء قاعدة target الحالية للصفوف المعروفة فقط. | اعتبار كل Unknown حالة موجبة. | لا توجد دلالة في المصدر تثبت إصابة هذه الصفوف. | الاستبعاد قد يسبب تحيزًا إذا كانت Unknown مرتبطة بخصائص العينة. | «هل نعتبر المجهول موجبًا؟» — لا نملك دليلًا، ونحتاج تفسير مصدر Unknown. |
| هل target معتمد؟ | لا؛ `ckd_present` مؤقت وصفي غير متحقق طبيًا. | اعتماد label كما هو أو استبداله بعتبات سريرية مفترضة. | لا يوجد مصدر يشرح اشتقاق `ckd_stage`. | قد تكون labels والارتباطات الناتجة خاطئة طبيًا. | «ما مصدر/كود اشتقاق المرحلة؟» — نحتاجه قبل اعتماد الهدف أو الانتقال للمرحلة الثانية. |
| ماذا تعني 7 و9؟ | تحويلها إلى missing في الأعمدة المدعومة بالـcodebook مع توثيق الأعداد. | إبقاؤها كقيم رقمية أو اعتبارها إجابة «لا». | دليل NHANES يعرّفها كرفض/لا أعرف لا كاستجابة موضوعية. | إذا كان ترميز عمود ما مختلفًا فسيتغير missing count؛ راجع crosswalk. | «نخلي 7 و9 أرقام؟» — لا، موثّق أنها رفض/لا أعرف في هذه الأسئلة. |
| كيف نصنف missing في فروع الأسئلة؟ | أهلية مجهولة عند فقد شرط الفرع؛ عدم الانطباق وmissing المؤكد فئتان مستقلتان. | تسمية كل missing في شرط فرع مفقود «لم يُسأل». | لا يمكن إثبات التخطي دون معرفة شرط الأهلية. | الخلط يقلل missing الحقيقي ويحرّف نسب الاستجابة. | «هل الخانة الفاضية معناها لم يُسأل؟» — فقط إذا أثبتت الإجابة السابقة ذلك. |
| كيف نتعامل مع `diabetes_pills`؟ | نُظهر الأهلية غير المحسومة عند غياب متغير prediabetes. | اعتبار كل إجابة فارغة عند diabetes=No غير منطبقة. | prediabetes شرط موثق لكنه غير موجود في CSV. | قد تُحسب حالات missing/skip خطأً. | «هل عندك متغير prediabetes؟» — غير موجود بالملف الحالي ونحتاجه لتحديد الأهلية. |
| هل النتائج تمثل السكان؟ | لا؛ تحليل وصفي غير موزون. | وصف نسب العينة بأنها انتشار وطني. | ملف المشروع لا يحتوي أوزان وتصميم العينة اللازمين. | تعميم غير صحيح على السكان. | «هل النسب انتشار سكاني؟» — لا، هي نسب العينة المتاحة فقط. |
| هل نبدأ المرحلة الثانية؟ | لا؛ نتوقف حتى تأكيد مصدر stage والهدف. | بدء preprocessing أو التدريب قبل التحقق. | تعريف target شرط سابق لأي إعداد نموذج. | تدريب نموذج على target غير موثوق. | «ننتقل للمرحلة الثانية؟» — بعد تزويد المصدر وموافقة صريحة فقط. |

### مراجع رسمية لمعاني الأكواد

- [NHANES DIQ_L (2021–2023): diabetes, insulin, oral medication](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm)
- [NHANES SMQ_L (2021–2023): cigarette questions and skip guidance](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm)
- [NHANES DEMO_L (2021–2023): adult education codes](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm)

## 7) حالة المرحلة

المرحلة الأولى شُغّلت وأُنتجت الملفات المدرجة في README. نتوقف هنا؛ لا يبدأ preprocessing أو تدريب/تقييم أو تطبيق أو تقرير نهائي حتى يقدّم المستخدم طريقة اشتقاق `ckd_stage` ويوافق صراحةً على تعريف target والمرحلة التالية.
"""
    (OUTPUT_DIR / "phase1_report.md").write_text(content, encoding="utf-8")


def run() -> dict[str, object]:
    if not DATA_PATH.is_file():
        raise FileNotFoundError(f"Source data not found: {DATA_PATH}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)

    source = pd.read_csv(DATA_PATH)
    cleaned, audit = clean_dataset(source)

    # Save under a new name. Never overwrite the source or the earlier output.
    cleaned.to_csv(OUTPUT_DIR / "CKD_Cleaned_Stage1.csv", index=False)

    overview = pd.DataFrame(
        {
            "column": source.columns,
            "dtype": [str(source[column].dtype) for column in source.columns],
            "source_non_missing": [int(source[column].notna().sum()) for column in source.columns],
            "source_missing": [int(source[column].isna().sum()) for column in source.columns],
            "cleaned_non_missing": [int(cleaned[column].notna().sum()) for column in cleaned.columns],
            "cleaned_missing": [int(cleaned[column].isna().sum()) for column in cleaned.columns],
            "cleaned_unique_including_missing": [
                int(cleaned[column].nunique(dropna=False)) for column in cleaned.columns
            ],
        }
    )
    _write_csv(overview, "dataset_overview.csv")

    for frame, filename, denominator in (
        (source, "missing_values_before.csv", len(source)),
        (cleaned, "missing_values_after.csv", len(cleaned)),
    ):
        missing = frame.isna().sum()
        _write_csv(
            pd.DataFrame(
                {
                    "column": missing.index,
                    "missing_count": missing.values,
                    "missing_percent": (missing.values / denominator * 100).round(4),
                    "rows": denominator,
                }
            ).sort_values(["missing_count", "column"], ascending=[False, True]),
            filename,
        )

    unknown = source.loc[source["ckd_stage"].eq(UNKNOWN_STAGE)]
    reason_columns = [
        "age",
        "serum_creatinine",
        "egfr",
        "urine_albumin",
        "urine_creatinine",
        "albumin_creatinine_ratio",
    ]
    unknown_missing = pd.DataFrame(
        [
            {
                "column": column,
                "rows": len(unknown),
                "missing_count": int(unknown[column].isna().sum()),
                "available_count": int(unknown[column].notna().sum()),
                "missing_percent": round(float(unknown[column].isna().mean() * 100), 2),
            }
            for column in reason_columns
        ]
    )
    _write_csv(unknown_missing, "unknown_stage_missingness.csv")

    stage_counts = (
        cleaned["ckd_stage"]
        .value_counts()
        .reindex(STAGE_ORDER, fill_value=0)
        .rename_axis("ckd_stage")
        .reset_index(name="count")
    )
    stage_counts["percent_of_cleaned"] = (stage_counts["count"] / len(cleaned) * 100).round(4)
    _write_csv(stage_counts, "stage_counts.csv")

    target_counts = (
        cleaned["ckd_present"]
        .value_counts()
        .reindex([0, 1], fill_value=0)
        .rename_axis("ckd_present")
        .reset_index(name="count")
    )
    target_counts["meaning"] = target_counts["ckd_present"].map(
        {
            0: "No CKD stage label (source label)",
            1: "CKD stage label present (provisional)",
        }
    )
    target_counts["percent"] = (target_counts["count"] / len(cleaned) * 100).round(4)
    _write_csv(target_counts, "target_counts.csv")

    stage_target = pd.crosstab(source["ckd_stage"], source["ckd_present"], dropna=False)
    stage_target.to_csv(OUTPUT_DIR / "source_stage_target_crosstab.csv")

    numeric = cleaned[CONTINUOUS_COLUMNS].apply(pd.to_numeric, errors="coerce")
    range_checks = pd.DataFrame(
        [
            {
                "column": column,
                "n_non_missing": int(numeric[column].notna().sum()),
                "minimum": numeric[column].min(),
                "maximum": numeric[column].max(),
                "negative_count": int(numeric[column].lt(0).sum()),
                "zero_count": int(numeric[column].eq(0).sum()),
            }
            for column in CONTINUOUS_COLUMNS
        ]
    )
    _write_csv(range_checks, "numeric_range_checks.csv")
    descriptive = numeric.agg(["count", "mean", "median", "std", "min", "max"]).T
    descriptive.index.name = "column"
    _write_csv(descriptive.reset_index(), "descriptive_statistics.csv")

    grouped = (
        cleaned.groupby("ckd_present", dropna=False)[CONTINUOUS_COLUMNS]
        .agg(["count", "mean", "median", "std", "min", "max"])
    )
    grouped.columns = [f"{column}_{stat}" for column, stat in grouped.columns]
    _write_csv(grouped.reset_index(), "numeric_by_target.csv")

    category_rows = []
    for column in CATEGORICAL_COLUMNS + ["ckd_stage"]:
        labels = cleaned[column].map(lambda value: _label_value(column, value))
        counts = pd.DataFrame({"ckd_present": cleaned["ckd_present"], "category": labels})
        grouped_counts = (
            counts.groupby(["ckd_present", "category"], dropna=False)
            .size()
            .rename("count")
            .reset_index()
        )
        totals = cleaned["ckd_present"].value_counts()
        grouped_counts["target_group_n"] = grouped_counts["ckd_present"].map(totals)
        grouped_counts["within_target_percent"] = (
            grouped_counts["count"] / grouped_counts["target_group_n"] * 100
        ).round(4)
        grouped_counts.insert(0, "column", column)
        category_rows.append(grouped_counts)
    _write_csv(pd.concat(category_rows, ignore_index=True), "categorical_within_target.csv")

    code_audit = _build_codebook_audit(source, cleaned)
    _write_csv(code_audit, "response_code_interpretations.csv")

    crosswalk = _build_nhanes_crosswalk(list(source.columns))
    _write_csv(crosswalk, "nhanes_column_crosswalk.csv")

    skip_audit, skip_cross = _skip_pattern_audit(cleaned)
    _write_csv(skip_audit, "skip_pattern_audit.csv")
    _write_csv(skip_cross, "skip_pattern_crosstabs.csv")
    skip_aware_rates = _skip_aware_category_rates(cleaned)
    _write_csv(skip_aware_rates, "categorical_within_target_skip_aware.csv")

    outlier_rows = []
    skew_rows = []
    for column in CONTINUOUS_COLUMNS:
        values = numeric[column].dropna()
        if values.empty:
            continue
        q1 = float(values.quantile(0.25))
        median = float(values.median())
        q3 = float(values.quantile(0.75))
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outlier_count = int(((values < low) | (values > high)).sum())
        outlier_rows.append(
            {
                "column": column,
                "n_non_missing": len(values),
                "q1": q1,
                "median": median,
                "q3": q3,
                "iqr": iqr,
                "lower_iqr_fence": low,
                "upper_iqr_fence": high,
                "outlier_count_not_removed": outlier_count,
                "outlier_percent_non_missing": round(outlier_count / len(values) * 100, 4),
            }
        )
        skew_rows.append(
            {
                "column": column,
                "n_non_missing": len(values),
                "skewness": float(values.skew()),
            }
        )
    _write_csv(pd.DataFrame(outlier_rows), "iqr_outliers.csv")
    _write_csv(pd.DataFrame(skew_rows), "skewness.csv")

    correlations = numeric.corrwith(cleaned["ckd_present"], method="pearson")
    correlation_rows = []
    for column, value in correlations.items():
        pair_n = int(numeric[column].notna().sum())
        correlation_rows.append(
            {
                "column": column,
                "pearson_with_ckd_present": value,
                "n_non_missing": pair_n,
                "interpretation_note": "Exploratory association only; not causal or model performance.",
            }
        )
    correlation_table = pd.DataFrame(correlation_rows)
    correlation_table["abs_correlation"] = correlation_table["pearson_with_ckd_present"].abs()
    _write_csv(
        correlation_table.sort_values("abs_correlation", ascending=False),
        "correlations_with_target.csv",
    )

    _make_charts(cleaned)

    summary: dict[str, object] = {
        **audit,
        "source_sha256": hashlib.sha256(DATA_PATH.read_bytes()).hexdigest(),
        "target_counts": {
            str(int(key)): int(value)
            for key, value in cleaned["ckd_present"].value_counts().sort_index().items()
        },
        "target_percent": {
            str(int(key)): round(float(value / len(cleaned) * 100), 4)
            for key, value in cleaned["ckd_present"].value_counts().sort_index().items()
        },
        "source_total_missing_cells": int(source.isna().sum().sum()),
        "cleaned_total_missing_cells": int(cleaned.isna().sum().sum()),
        "skip_pattern_partition_rows": {
            str(variable): int(group["count"].sum())
            for variable, group in skip_audit.groupby("variable")
        },
        "crosswalk_status_counts": {
            str(status): int(count)
            for status, count in crosswalk["mapping_status"].value_counts().items()
        },
        "refused_dont_know_converted_source": {
            column: int(pd.to_numeric(source[column], errors="coerce").isin([7, 9]).sum())
            for column in CODE_LABELS
        },
        "charts_generated": sorted(path.name for path in CHART_DIR.glob("*.png")),
    }
    (OUTPUT_DIR / "run_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    _write_phase_report(
        cleaned,
        audit,
        pd.read_csv(OUTPUT_DIR / "missing_values_before.csv"),
        pd.read_csv(OUTPUT_DIR / "missing_values_after.csv"),
        unknown_missing,
        code_audit,
        pd.read_csv(OUTPUT_DIR / "numeric_by_target.csv"),
        pd.read_csv(OUTPUT_DIR / "correlations_with_target.csv"),
        pd.read_csv(OUTPUT_DIR / "skewness.csv"),
        pd.read_csv(OUTPUT_DIR / "iqr_outliers.csv"),
        skip_aware_rates,
        range_checks,
        crosswalk,
    )

    print("Phase 1 cleaning and EDA completed.")
    print(f"Source rows/columns: {source.shape[0]} / {source.shape[1]}")
    print(
        f"Excluded Unknown stage: {audit['unknown_stage_rows_excluded']}; "
        f"cleaned rows/columns: {cleaned.shape[0]} / {cleaned.shape[1]}"
    )
    print("Target counts:", cleaned["ckd_present"].value_counts().sort_index().to_dict())
    print("Exact duplicate rows removed:", audit["exact_duplicates_removed"])
    print("Duplicate participant IDs:", audit["duplicate_participant_ids"])
    print("Output directory:", OUTPUT_DIR.relative_to(ROOT))
    print("Charts:", len(list(CHART_DIR.glob("*.png"))))
    print("No preprocessing or model training was run.")
    return summary


if __name__ == "__main__":
    run()
