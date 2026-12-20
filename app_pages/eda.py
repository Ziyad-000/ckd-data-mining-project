import pandas as pd
import streamlit as st

from app_utils import (
    analysis_categorical_columns, analysis_numeric_columns, display_series,
    display_value, format_number, is_ckd_example, skew_summary,
    strongest_correlations, suggest_target,
)

st.title("EDA")
st.caption("Descriptive summaries and relationships. Correlation does not imply causation.")
frame = st.session_state.get("current_frame")
if frame is None:
    st.info("Load a dataset first from Data Explorer.", icon=":material/info:")
    st.stop()
ckd_mode = is_ckd_example(st.session_state.get("data_source_name"))
numeric = analysis_numeric_columns(frame, ckd_mode)
categorical = analysis_categorical_columns(frame, ckd_mode)

tab_summary, tab_target, tab_corr = st.tabs(["Summary", "Target comparison", "Correlations"])
with tab_summary:
    if numeric:
        default = numeric.index("age") if "age" in numeric else 0
        column = st.selectbox("Numeric measurement", numeric, index=default, key="eda_numeric")
        info = skew_summary(frame[column])
        cols = st.columns(6)
        for col, (label, value) in zip(cols, [
            ("Mean", format_number(info["mean"])), ("Median", format_number(info["median"])),
            ("Skewness", f"{info['skew']:.2f}"), ("Std dev", format_number(frame[column].std())),
            ("Min", format_number(info["min"])), ("Max", format_number(info["max"])),
        ]):
            col.metric(label, value, border=True)
        st.caption(f"Based on {info['count']:,} valid values; {len(frame) - info['count']:,} missing are excluded from these statistics.")
        if ckd_mode and column in {"egfr", "serum_creatinine", "albumin_creatinine_ratio", "urine_albumin", "urine_creatinine"}:
            st.caption("Diagnostic-definition column: useful for EDA, but excluded from model training to prevent leakage.")
        if abs(info["skew"]) > 2:
            st.warning(
                f"{column} is highly skewed (skewness {info['skew']:.2f}): a few very large values pull the mean "
                f"({format_number(info['mean'])}) away from the median ({format_number(info['median'])}). "
                "Use the log-scale view in Visualization to read its shape; the data itself is not changed."
            )
        describe = frame[numeric].describe().transpose()
        st.dataframe(describe.style.format({c: ("{:,.0f}" if c == "count" else "{:,.2f}") for c in describe.columns}), width="stretch")
        st.caption("IDs and coded survey categories are excluded here because their means would be meaningless.")
    if categorical:
        column = st.selectbox("Categorical column", categorical, key="eda_categorical")
        labels = display_series(frame, column, ckd_mode)
        counts = labels.value_counts().head(20)
        table = counts.rename_axis(column).reset_index(name="rows")
        table["rows"] = table["rows"].map(lambda v: f"{v:,}")
        table["percent"] = (counts.to_numpy() / len(frame) * 100).round(1)
        table["percent"] = table["percent"].map(lambda v: f"{v:.1f}%")
        st.dataframe(table, hide_index=True, width="stretch")
        if labels.nunique() > 20:
            st.caption(f"Showing the 20 largest of {labels.nunique():,} categories; percentages use all {len(frame):,} rows, so they do not sum to 100%.")
        if ckd_mode and column == "ckd_stage":
            st.caption("ckd_stage is another form of the target: useful for EDA, never a model feature.")
        if ckd_mode and column in {"insulin_use", "diabetes_pills", "current_smoker"}:
            st.info("Structural missingness: this question only applies to a subgroup. 'Not applicable / missing' is kept as its own category for the model; log transform does not apply to missing answers.")

with tab_target:
    if ckd_mode:
        target = "ckd_present"
        st.info("CKD target is fixed: ckd_present (0 = No CKD label, 1 = CKD label). This is a dataset label, not a confirmed diagnosis.")
    else:
        options = [c for c in frame.columns if 2 <= frame[c].dropna().nunique() <= 20]
        suggested = suggest_target(frame)
        target = st.selectbox("Target / grouping column", options, index=options.index(suggested) if suggested in options else 0, key="eda_target") if options else None
    if target and numeric:
        choices = [c for c in numeric if c != target]
        default = choices.index("age") if "age" in choices else 0
        value = st.selectbox("Numeric value to compare", choices, index=default, key="eda_value")
        grouped = frame.groupby(target, dropna=False)[value].agg(["count", "mean", "median", "std"]).reset_index()
        grouped[target] = grouped[target].map(lambda v: display_value(target, v, ckd_mode))
        grouped["count"] = grouped["count"].map(lambda v: f"{int(v):,}")
        st.dataframe(grouped.style.format({"mean": "{:,.2f}", "median": "{:,.2f}", "std": "{:,.2f}"}), hide_index=True, width="stretch")
        st.caption("Compare mean and median together, especially for skewed medical measurements. Group sizes (count) matter.")
        if ckd_mode and value in {"egfr", "serum_creatinine", "albumin_creatinine_ratio", "urine_albumin", "urine_creatinine"}:
            st.caption("This is a diagnostic-definition column, so a large group difference is expected and must not be used as a model feature.")
    if target and categorical:
        choices = [c for c in categorical if c != target and not (ckd_mode and c == "ckd_stage")]
        if choices:
            column = st.selectbox("Categorical rate by target", choices, key="eda_rate_column")
            data = pd.DataFrame({
                column: display_series(frame, column, ckd_mode),
                target: display_series(frame, target, ckd_mode),
            })
            top = data[column].value_counts().head(12).index
            data = data[data[column].isin(top)]
            rates = pd.crosstab(data[column], data[target], normalize="index").mul(100)
            if ckd_mode:
                rates = rates.reindex(columns=[c for c in ["No CKD label (0)", "CKD label (1)"] if c in rates.columns])
            st.dataframe(rates.style.format("{:.1f}%"), width="stretch")
            st.caption("Each row sums to 100%, so categories of different sizes can be compared fairly.")
            if data[column].nunique() >= 12 and display_series(frame, column, ckd_mode).nunique() > 12:
                st.caption("Showing only the 12 largest categories.")

with tab_corr:
    corr_table = strongest_correlations(frame, 15)
    st.dataframe(corr_table.style.format({"correlation": "{:.3f}"}), hide_index=True, width="stretch")
    st.caption("Measurements only: IDs, coded categories and the CKD target are excluded. Diagnostic columns are shown for EDA only and stay out of training. Strong correlation can warn about leakage or duplicated information; it does not prove causation.")
