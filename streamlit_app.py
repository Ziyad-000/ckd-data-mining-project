from __future__ import annotations

import streamlit as st

from app_utils import CKD_SOURCE_NAME


st.set_page_config(page_title="Data Mining Project", page_icon=":material/analytics:", layout="wide")
st.markdown(
    """
    <style>
    [data-testid="stToastContainer"] {
        top: 1rem;
        left: 50%;
        right: auto;
        transform: translateX(-50%);
        align-items: center;
    }
    [data-testid="stToast"] {
        border-radius: 16px;
        border: 1px solid rgba(45, 212, 191, 0.55);
        background: rgba(13, 27, 42, 0.96);
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
        padding: 0.35rem 0.6rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
for key, value in {
    "current_frame": None,
    "original_frame": None,
    "data_source_name": "",
    "preprocessing_config": None,
    "trained_model": None,
    "training_metrics": None,
    "last_chart_html": None,
    "cleaning_audit": None,
    "upload_signature": None,
    "pending_toast": None,
}.items():
    st.session_state.setdefault(key, value)

with st.sidebar:
    st.markdown("### Data Mining")
    frame = st.session_state.get("current_frame")
    if frame is None:
        st.caption("No dataset loaded yet. Start in Data Explorer.")
    else:
        source = st.session_state.get("data_source_name") or "Uploaded dataset"
        mode = "CKD example (fixed target/features)" if source == CKD_SOURCE_NAME else "Generic dataset"
        st.caption(f"**{source}**\n\n{mode}\n\n{len(frame):,} rows × {len(frame.columns):,} columns")

page = st.navigation(
    {
        "": [
            st.Page("app_pages/dashboard.py", title="Dashboard", icon=":material/dashboard:"),
            st.Page("app_pages/data_explorer.py", title="Data Explorer", icon=":material/table_view:"),
        ],
        "Analysis": [
            st.Page("app_pages/cleaning.py", title="Data Cleaning", icon=":material/cleaning_services:"),
            st.Page("app_pages/eda.py", title="EDA", icon=":material/query_stats:"),
            st.Page("app_pages/visualization.py", title="Visualization", icon=":material/bar_chart:"),
        ],
        "Modeling": [
            st.Page("app_pages/preprocessing.py", title="Preprocessing", icon=":material/tune:"),
            st.Page("app_pages/machine_learning.py", title="Machine Learning", icon=":material/model_training:"),
            st.Page("app_pages/prediction.py", title="Prediction", icon=":material/psychology:"),
        ],
        "Output": [
            st.Page("app_pages/export.py", title="Export", icon=":material/download:"),
        ],
    },
    position="sidebar",
)
pending_toast = st.session_state.pop("pending_toast", None)
if pending_toast:
    st.toast(pending_toast, icon=":material/check_circle:")
page.run()
