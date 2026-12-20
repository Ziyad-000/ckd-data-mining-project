from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app_utils import is_ckd_example, train_compare_models

ROOT = Path(__file__).resolve().parents[1]
st.title("Machine Learning")
frame = st.session_state.get("current_frame")
if frame is None:
    st.info("Load a dataset first.", icon=":material/info:")
    st.stop()
config = st.session_state.get("preprocessing_config")
if not config or not config.get("target") or not config.get("features"):
    st.warning("Open Preprocessing first so the target and features are set.")
    st.stop()

ckd_mode = is_ckd_example(st.session_state.get("data_source_name"))
if ckd_mode:
    st.caption("✓ CKD setup is fixed: target ckd_present, 13 approved features, no leakage columns.")
    saved_path = ROOT / "outputs" / "stage2" / "test_metrics.csv"
    if saved_path.exists():
        st.subheader("Saved project result (Phase 2)")
        saved = pd.read_csv(saved_path)
        cols = [c for c in ["model", "cv_f1", "cv_recall", "accuracy", "precision", "recall", "f1", "roc_auc"] if c in saved.columns]
        saved_display = saved[cols].copy()
        saved_display["model"] = saved_display["model"].replace({"LogisticRegression": "Logistic Regression", "DecisionTree": "Decision Tree", "RandomForest": "Random Forest", "GradientBoosting": "Gradient Boosting"})
        st.dataframe(saved_display.style.format({c: "{:.3f}" for c in cols if c != "model"}), hide_index=True, width="stretch")
        st.caption("Decision Tree was selected by cross-validation F1. Random Forest had higher test ROC-AUC, but test data was not used for selection.")
else:
    st.caption(f"Generic training for target **{config['target']}** using {len(config['features'])} selected features.")

st.caption(("Retraining here uses simple default hyperparameters for comparison; it does not replace the saved tuned Phase 2 pipeline. " if ckd_mode else "Training here uses simple default hyperparameters for comparison. ") + " Models: Dummy, Logistic Regression, KNN, Decision Tree, Random Forest, Gradient Boosting, and Soft Voting. Soft Voting averages model probabilities; Hard Voting would count class votes.")
if st.button("Train and compare models", type="primary", width="stretch"):
    with st.spinner("Training seven pipelines and cross-validating on training data..."):
        try:
            result = train_compare_models(
                frame, config["target"], config["features"], config["test_size"],
                config["random_state"], config["numeric_fill"],
                "Unknown" if config["categorical_fill"] == "Unknown" else "Mode",
                config["scaling"], config["encoding"],
            )
            st.session_state.training_metrics = result
            st.session_state.trained_model = result["best_pipeline"]
            pretty_best = {'LogisticRegression': 'Logistic Regression', 'DecisionTree': 'Decision Tree', 'RandomForest': 'Random Forest', 'GradientBoosting': 'Gradient Boosting', 'SoftVoting': 'Soft Voting'}.get(result['best_name'], result['best_name'])
            st.toast(f"Done. Selected by cross-validation: {pretty_best} ({result['train_rows']:,} train / {result['test_rows']:,} test rows).", icon=":material/check_circle:")
        except Exception as error:
            st.error(f"Training could not finish: {error}")

result = st.session_state.get("training_metrics")
if result is not None:
    st.subheader("Model comparison")
    st.caption(result["selection_rule"])
    display = result["metrics"].copy()
    pretty = display.copy()
    pretty["model"] = pretty["model"].replace({"LogisticRegression": "Logistic Regression", "DecisionTree": "Decision Tree", "RandomForest": "Random Forest", "GradientBoosting": "Gradient Boosting", "SoftVoting": "Soft Voting"})
    metric_cols = [c for c in pretty.columns if c not in {"model", "tn", "fp", "fn", "tp"}]
    st.dataframe(pretty.style.format({c: "{:.3f}" for c in metric_cols}), hide_index=True, width="stretch")
    st.caption("CV columns come from cross-validation on training data (used for selection). The other metrics are on the held-out test set, reported once.")
    best = display[display["model"] == result["best_name"]].iloc[0]
    cols = st.columns(5)
    for col, label, key in zip(cols, ["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"], ["accuracy", "precision", "recall", "f1", "roc_auc"]):
        col.metric(label, f"{best[key]:.3f}", border=True)
    pretty_best = {"LogisticRegression": "Logistic Regression", "DecisionTree": "Decision Tree", "RandomForest": "Random Forest", "GradientBoosting": "Gradient Boosting", "SoftVoting": "Soft Voting"}.get(result["best_name"], result["best_name"])
    st.caption(f"Selected model: **{pretty_best}**. Recall shows how many real positives were detected; Precision shows how many positive predictions were correct.")

    tab_roc, tab_cm = st.tabs(["ROC curves", "Confusion matrices"])
    with tab_roc:
        fig = go.Figure()
        for name, curve in result["roc_curves"].items():
            auc = display.loc[display["model"] == name, "roc_auc"].iloc[0]
            pretty_name = {"LogisticRegression": "Logistic Regression", "DecisionTree": "Decision Tree", "RandomForest": "Random Forest", "GradientBoosting": "Gradient Boosting", "SoftVoting": "Soft Voting"}.get(name, name)
            fig.add_trace(go.Scatter(x=curve["fpr"], y=curve["tpr"], mode="lines", name=f"{pretty_name} (AUC {auc:.3f})"))
        fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Chance", line={"dash": "dash", "color": "#94A3B8"}))
        fig.update_layout(template="plotly_dark", title="ROC curves on the test set", xaxis_title="False positive rate", yaxis_title="True positive rate", paper_bgcolor="#0B1220", plot_bgcolor="#111C2E", font={"color": "#E5EDF7"})
        st.plotly_chart(fig, width="stretch")
    with tab_cm:
        model_name = st.selectbox("Model", display["model"].tolist(), index=display["model"].tolist().index(result["best_name"]))
        matrix = result["matrices"][model_name]
        fig = px.imshow(matrix, text_auto=",d", x=["Predicted: No (0)", "Predicted: Yes (1)"], y=["Actual: No (0)", "Actual: Yes (1)"], color_continuous_scale="Teal")
        fig.update_layout(template="plotly_dark", title=f"Confusion matrix — {model_name}", paper_bgcolor="#0B1220", plot_bgcolor="#111C2E", font={"color": "#E5EDF7"})
        st.plotly_chart(fig, width="stretch")
        tn, fp, fn, tp = matrix[0][0], matrix[0][1], matrix[1][0], matrix[1][1]
        st.caption(f"Rows are the actual label, columns are the prediction. TN {tn:,} · FP {fp:,} false alarms · FN {fn:,} missed positives · TP {tp:,} detected positives.")
