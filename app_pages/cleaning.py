import streamlit as st

from app_utils import CKD_FEATURES, CKD_TARGET, analysis_numeric_columns, apply_cleaning, format_number, iqr_outliers, is_ckd_example, missing_table

st.title("Data Cleaning")
st.caption("Inspect first, preview the effect, then apply. Nothing is deleted automatically.")
frame = st.session_state.get("current_frame")
if frame is None:
    st.info("Load a dataset first.", icon=":material/info:")
    st.stop()
ckd_mode = is_ckd_example(st.session_state.get("data_source_name"))
if ckd_mode:
    st.info("CKD example: the target and 13 approved model features are protected and cannot be dropped here.")
    st.caption(
        "Two different problems, two different fixes: (1) structural missingness - insulin/diabetes-pills/current-smoking "
        "questions only apply to a subgroup, so missing is kept as 'Not applicable / Unknown' for the model; "
        "(2) skewed measurements such as urine albumin are handled with a log-scale view in Visualization. "
        "Log does not fix missing answers."
    )

tab_missing, tab_duplicates, tab_outliers = st.tabs(["Missing values", "Duplicates", "Outliers"])
with tab_missing:
    missing = missing_table(frame).copy()
    missing["missing_count"] = missing["missing_count"].map(lambda v: f"{int(v):,}")
    missing["missing_percent"] = missing["missing_percent"].map(lambda v: f"{v:.1f}%")
    st.dataframe(missing, hide_index=True, width="stretch")
with tab_duplicates:
    count = int(frame.duplicated().sum())
    st.metric("Complete duplicate rows", count, border=True)
    if count:
        st.dataframe(frame[frame.duplicated()].head(100), hide_index=True, width="stretch")
    else:
        st.caption("✓ No complete duplicate rows.")
with tab_outliers:
    numeric = analysis_numeric_columns(frame, ckd_mode)
    if numeric:
        default = numeric.index("age") if "age" in numeric else 0
        column = st.selectbox("Numeric column", numeric, index=default, key="outlier_column")
        count, lower, upper = iqr_outliers(frame, column)
        c1, c2, c3 = st.columns(3)
        c1.metric("Outside IQR limits", f"{count:,}", border=True)
        c2.metric("Lower bound", format_number(lower), border=True)
        c3.metric("Upper bound", format_number(upper), border=True)
        st.caption("IQR only flags values for inspection. Medical outliers can be real severe cases, so they are not deleted.")
        if upper == lower:
            st.caption("IQR is zero here (most values are identical), so every different value is flagged. Treat this count with caution.")
    else:
        st.caption("No numeric columns are available.")

st.subheader("Cleaning choices")
drop_duplicates = st.checkbox("Delete complete duplicate rows", value=False)
drop_rule = st.segmented_control("Columns with many missing values", ["Keep all", "Drop above threshold"], default="Keep all")
threshold = st.slider("Drop columns missing more than (%)", 0, 100, 50) if drop_rule == "Drop above threshold" else None
if threshold is not None:
    max_missing = float(frame.isna().mean().max() * 100)
    st.caption(f"Highest missing share in any column: {max_missing:.1f}%. "
               + ("CKD target and approved features are protected, so they stay even above the threshold." if ckd_mode else "Columns above the threshold will be dropped in the preview."))
c1, c2 = st.columns(2)
with c1:
    numeric_method = st.segmented_control("Numeric missing values", ["Leave for Pipeline", "Median", "Mean"], default="Leave for Pipeline")
with c2:
    categorical_method = st.segmented_control("Categorical missing values", ["Leave for Pipeline", "Unknown", "Mode"], default="Leave for Pipeline")
st.caption("For model training, leaving missing values for the Pipeline is usually safer because imputation is learned from training data only.")

protected = {CKD_TARGET, *CKD_FEATURES} if ckd_mode else set()
preview, audit = apply_cleaning(
    frame, drop_duplicates=drop_duplicates, drop_high_missing_columns=threshold,
    numeric_method=None if numeric_method == "Leave for Pipeline" else numeric_method.lower(),
    categorical_method=None if categorical_method == "Leave for Pipeline" else categorical_method.lower(),
    protected_columns=protected, ckd_mode=ckd_mode,
)
p1, p2, p3 = st.columns(3)
p1.metric("Rows after preview", f"{audit['after']['rows']:,}", border=True)
p2.metric("Columns after preview", audit["after"]["columns"], border=True)
p3.metric("Missing cells after preview", f"{audit['after']['missing_cells']:,}", border=True)
dropped = [c for c in frame.columns if c not in preview.columns]
if dropped:
    st.warning(f"Columns that would be dropped: {', '.join(dropped)}")

original = st.session_state.get("original_frame")
is_original = original is not None and frame.equals(original)
if is_original:
    st.caption("Current state: original loaded dataset. Cleaning has not changed it yet.")
else:
    st.caption("Current state: cleaned dataset. Restore returns to the original loaded dataset.")

c_apply, c_reset = st.columns(2)
with c_apply:
    if st.button("Apply cleaning", type="primary", width="stretch"):
        if preview.equals(frame):
            st.toast("Already applied: these choices change nothing.", icon=":material/info:")
        else:
            st.session_state.current_frame = preview
            st.session_state.cleaning_audit = audit
            st.session_state.trained_model = None
            st.session_state.training_metrics = None
            st.session_state.pending_toast = (
                f"Cleaning applied: {audit['before']['rows']:,} to {audit['after']['rows']:,} rows, "
                f"{audit['before']['missing_cells']:,} to {audit['after']['missing_cells']:,} missing cells."
            )
            st.rerun()
with c_reset:
    if st.button("Restore original dataset", width="stretch"):
        if original is None or is_original:
            st.toast("Already original: nothing to restore.", icon=":material/info:")
        else:
            st.session_state.current_frame = original.copy(deep=True)
            st.session_state.trained_model = None
            st.session_state.training_metrics = None
            st.session_state.cleaning_audit = None
            st.session_state.pending_toast = f"Original restored: {len(original):,} rows."
            st.rerun()
