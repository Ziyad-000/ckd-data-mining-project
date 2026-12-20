from pathlib import Path

import pandas as pd
import streamlit as st

from app_utils import CKD_SOURCE_NAME, analysis_numeric_columns, is_ckd_example, read_uploaded, set_loaded_dataset

ROOT = Path(__file__).resolve().parents[1]
st.title("Data Explorer")
st.caption("Inspect the current dataset before any further operation in the app.")

frame = st.session_state.get("current_frame")
with st.expander("Load or replace dataset", expanded=frame is None):
    st.caption("Load the prepared CKD example, test with UCI Adult, or upload any CSV/Excel dataset. "
               "Loading a new dataset clears old preprocessing, training and prediction results.")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Load CKD example", type="primary", width="stretch"):
            frame = pd.read_csv(ROOT / "outputs" / "stage1_qa_followup" / "CKD_Cleaned_Stage1.csv")
            set_loaded_dataset(st.session_state, frame, CKD_SOURCE_NAME)
            st.session_state.pending_toast = "Prepared CKD example loaded: 6,326 known-stage rows (Unknown removed in Phase 1). Target and the 13 model features are fixed."
            st.rerun()
    with c2:
        if st.button("Load Adult test dataset", width="stretch"):
            frame = pd.read_csv(ROOT / "test_datasets" / "adult.csv")
            set_loaded_dataset(st.session_state, frame, "UCI Adult test dataset")
            st.session_state.pending_toast = f"Adult loaded: {len(frame):,} rows. Suggested target: income."
            st.rerun()

    uploaded = st.file_uploader("Or upload your own CSV or Excel file", type=["csv", "xlsx", "xls"], key="data_upload")
    if uploaded is not None:
        signature = (uploaded.name, uploaded.size)
        if st.session_state.get("upload_signature") != signature:
            try:
                frame = read_uploaded(uploaded)
                set_loaded_dataset(st.session_state, frame, uploaded.name)
                st.session_state.upload_signature = signature
                st.session_state.pending_toast = f"Loaded {len(frame):,} rows and {len(frame.columns)} columns from {uploaded.name}."
                st.rerun()
            except Exception as error:
                st.error(f"Could not read the file: {error}")

frame = st.session_state.get("current_frame")
if frame is not None:
    if is_ckd_example(st.session_state.get("data_source_name")):
        st.caption(f"Current source: **{st.session_state.get('data_source_name')}** · "
                   f"{len(frame):,} rows × {len(frame.columns)} columns · prepared known-stage example: "
                   "the original 11,933 rows had 5,607 Unknown-stage records removed in Phase 1, "
                   "so this is not the raw file")
    else:
        st.caption(f"Current source: **{st.session_state.get('data_source_name', 'Uploaded data')}** · "
                   f"{len(frame):,} rows × {len(frame.columns)} columns · shown as loaded, before cleaning in the app")
    tab_first, tab_last, tab_types = st.tabs(["First rows", "Last rows", "Columns & statistics"])
    with tab_first:
        st.dataframe(frame.head(100), hide_index=True, height=330, width="stretch")
    with tab_last:
        st.dataframe(frame.tail(100), hide_index=True, height=330, width="stretch")
    with tab_types:
        types = pd.DataFrame({
            "column": frame.columns,
            "dtype": frame.dtypes.astype(str).to_numpy(),
            "missing": [f"{int(v):,}" for v in frame.isna().sum().to_numpy()],
            "unique_values": [f"{frame[c].nunique(dropna=True):,}" for c in frame.columns],
        })
        st.dataframe(types, hide_index=True, width="stretch")
        numeric_cols = analysis_numeric_columns(frame, is_ckd_example(st.session_state.get("data_source_name")))
        if numeric_cols:
            st.subheader("Numeric descriptive statistics")
            st.dataframe(frame[numeric_cols].describe().transpose().style.format(lambda v: f"{v:,.2f}"), width="stretch")
            st.caption("IDs and coded survey categories are excluded: their averages would be meaningless.")
