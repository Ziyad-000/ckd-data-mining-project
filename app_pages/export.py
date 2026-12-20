from pathlib import Path

import streamlit as st

from app_utils import analysis_summary_text, dataframe_csv_bytes, dataframe_excel_bytes, model_download_bytes

ROOT = Path(__file__).resolve().parents[1]
st.title("Export")
st.caption("Only downloads that exist for the current session are shown.")
frame = st.session_state.get("current_frame")
result = st.session_state.get("training_metrics")

if frame is None:
    st.info("Load a dataset first to export data and an analysis summary.", icon=":material/info:")
else:
    st.subheader("Current dataset")
    c1, c2 = st.columns(2)
    with c1:
        st.download_button("Download current data (CSV)", dataframe_csv_bytes(frame), "cleaned_data.csv", "text/csv", width="stretch")
    with c2:
        try:
            st.download_button(
                "Download current data (Excel)", dataframe_excel_bytes(frame), "cleaned_data.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch",
            )
        except Exception as error:
            st.caption(f"Excel export unavailable: {error}")
    st.download_button(
        "Download analysis summary (Markdown)",
        analysis_summary_text(frame, st.session_state.get("data_source_name", ""), result),
        "analysis_summary.md", "text/markdown", width="stretch",
    )

if st.session_state.get("last_chart_html"):
    st.subheader("Last chart")
    st.download_button("Download last chart (HTML)", st.session_state.last_chart_html, "chart.html", "text/html", width="stretch")

if result is not None:
    st.subheader("Training outputs")
    c1, c2 = st.columns(2)
    with c1:
        st.download_button("Download model metrics (CSV)", result["metrics"].to_csv(index=False), "model_metrics.csv", "text/csv", width="stretch")
    with c2:
        st.download_button("Download selected trained model", model_download_bytes(result["best_pipeline"]), "trained_pipeline.joblib", "application/octet-stream", width="stretch")
else:
    st.caption("Model metrics and trained-model downloads will appear after training in Machine Learning.")

report_path = ROOT / "report" / "Final_Report.md"
if report_path.exists():
    st.subheader("Project report")
    st.download_button("Download final report (Markdown)", report_path.read_bytes(), "Final_Report.md", "text/markdown", width="stretch")
