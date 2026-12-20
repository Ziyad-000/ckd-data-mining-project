import streamlit as st

from app_utils import (
    analysis_categorical_columns, analysis_numeric_columns, display_series,
    duplicate_count, is_ckd_example, missing_table, suggest_target,
)

st.title("Dashboard")
st.caption("Overview of the dataset currently loaded in this session.")
frame = st.session_state.get("current_frame")
if frame is None:
    st.info("Load the CKD example, the Adult test dataset, or your own CSV/Excel file from Data Explorer.", icon=":material/info:")
    st.stop()

source = st.session_state.get("data_source_name") or "Uploaded dataset"
ckd_mode = is_ckd_example(source)
st.caption(f"Source: **{source}**" + (" — target and model features are fixed for this example." if ckd_mode else ""))
metrics = [
    ("Rows", f"{len(frame):,}"), ("Columns", f"{len(frame.columns):,}"),
    ("Numeric measurements", f"{len(analysis_numeric_columns(frame, ckd_mode)):,}"),
    ("Categorical columns", f"{len(analysis_categorical_columns(frame, ckd_mode)):,}"),
    ("Missing cells", f"{int(frame.isna().sum().sum()):,}"),
    ("Duplicate rows", f"{duplicate_count(frame):,}"),
]
for start in range(0, len(metrics), 3):
    cols = st.columns(3)
    for col, (label, value) in zip(cols, metrics[start:start + 3]):
        col.metric(label, value, border=True)
if ckd_mode:
    st.caption("Coded survey answers (education, diabetes, smoking) count as categorical, even though the CSV stores them as numbers. The participant ID and target are not counted as measurements, so the two counts do not add up to all columns.")

target = "ckd_present" if ckd_mode else suggest_target(frame)
if target and target in frame.columns:
    st.subheader(f"Target distribution — {target}")
    counts = display_series(frame, target, ckd_mode).value_counts(dropna=False)
    table = counts.rename_axis(target).reset_index(name="rows")
    table["share"] = (table["rows"] / len(frame) * 100).map(lambda v: f"{v:.1f}%")
    table["rows"] = table["rows"].map(lambda v: f"{v:,}")
    st.dataframe(table, hide_index=True, width="stretch")
    if ckd_mode:
        st.caption("43.2% is the CKD-label share inside this filtered known-stage sample, not CKD prevalence in the general population.")

st.subheader("Highest missing-value rates")
missing = missing_table(frame).head(15).copy()
missing["missing_count"] = missing["missing_count"].map(lambda v: f"{int(v):,}")
missing["missing_percent"] = missing["missing_percent"].map(lambda v: f"{v:.1f}%")
st.dataframe(missing, hide_index=True, width="stretch")
st.caption("Missing does not always mean lost information: insulin, diabetes pills and current-smoking questions only apply to a subgroup (structural missingness).")
