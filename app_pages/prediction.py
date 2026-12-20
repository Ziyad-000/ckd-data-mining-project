from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

from app_utils import CKD_FEATURES, CKD_PROHIBITED

ROOT = Path(__file__).resolve().parents[1]
CKD_PIPELINE = ROOT / "outputs" / "stage2" / "best_pipeline.joblib"

ETHNICITIES = ["Mexican American", "Other Hispanic", "Non-Hispanic White", "Non-Hispanic Black", "Non-Hispanic Asian", "Other/Multiracial"]
EDUCATION = {
    "Less than 9th grade": "1.0", "9th–11th grade": "2.0", "High school / GED": "3.0",
    "Some college / Associate degree": "4.0", "College graduate or above": "5.0", "Unknown": "Unknown",
}
YES_NO_UNKNOWN = {"Yes": "1.0", "No": "2.0", "Unknown / not applicable": "Unknown"}
PRESETS = {
    "Typical adult": dict(age=50, poverty=2.5, bmi=27.0, systolic=120, diastolic=80),
    "Lower-risk example": dict(age=30, poverty=3.5, bmi=24.0, systolic=110, diastolic=70),
    "Higher-risk example": dict(age=72, poverty=1.2, bmi=31.0, systolic=155, diastolic=90),
}

st.title("Prediction")
mode = st.segmented_control("Prediction mode", ["CKD demo", "Session model"], default="CKD demo", key="prediction_mode")

if mode == "CKD demo":
    st.warning("This predicts the dataset label only. It is not a confirmed medical diagnosis.", icon=":material/medical_information:")
    if not CKD_PIPELINE.exists():
        st.error("The saved CKD pipeline is missing.")
        st.stop()
    pipeline = joblib.load(CKD_PIPELINE)
    tab_person, tab_batch = st.tabs(["One person", "Upload a batch"])
    with tab_person:
        preset_name = st.selectbox("Start from an example", list(PRESETS), key="ckd_preset")
        preset = PRESETS[preset_name]
        c1, c2, c3 = st.columns(3)
        with c1:
            age = st.number_input("Age (years)", 1, 100, preset["age"], key=f"age_{preset_name}")
            gender = st.selectbox("Gender", ["Female", "Male"], key="ckd_gender")
            bmi = st.number_input("BMI", 10.0, 80.0, preset["bmi"], step=0.1, key=f"bmi_{preset_name}")
        with c2:
            poverty = st.number_input("Poverty-income ratio", 0.0, 5.0, preset["poverty"], step=0.1, key=f"poverty_{preset_name}")
            systolic = st.number_input("Systolic BP (upper number)", 60, 260, preset["systolic"], key=f"sys_{preset_name}")
            diastolic = st.number_input("Diastolic BP (lower number)", 30, 180, preset["diastolic"], key=f"dia_{preset_name}")
        with c3:
            ethnicity = st.selectbox("Ethnicity", ETHNICITIES, index=2, key="ckd_ethnicity")
            education_label = st.selectbox("Education level", list(EDUCATION), index=4, key="ckd_education")
            diabetes_label = st.selectbox("Diabetes diagnosed?", ["No", "Yes", "Borderline"], key="ckd_diabetes")
        c4, c5, c6 = st.columns(3)
        with c4:
            insulin_label = st.selectbox("Uses insulin?", list(YES_NO_UNKNOWN), index=2, key="ckd_insulin")
        with c5:
            pills_label = st.selectbox("Takes diabetes pills?", list(YES_NO_UNKNOWN), index=2, key="ckd_pills")
        with c6:
            ever_label = st.selectbox("Ever smoked?", list(YES_NO_UNKNOWN), index=1, key="ckd_ever")
        current_label = st.selectbox(
            "Current smoking", ["Not at all", "Some days", "Every day", "Unknown / never smoked"],
            key="ckd_current",
        )
        current_code = {"Every day": "1.0", "Some days": "2.0", "Not at all": "3.0", "Unknown / never smoked": "Unknown"}[current_label]
        diabetes_code = {"Yes": "1.0", "No": "2.0", "Borderline": "3.0"}[diabetes_label]
        if diastolic >= systolic:
            st.warning("Diastolic BP is normally lower than systolic BP. Check the two numbers.")
        if st.button("Predict CKD dataset label", type="primary", width="stretch"):
            person = pd.DataFrame([{
                "age": age, "poverty_income_ratio": poverty, "bmi": bmi,
                "bp_systolic": systolic, "bp_diastolic": diastolic, "gender": gender,
                "ethnicity": ethnicity, "education_level": EDUCATION[education_label],
                "diabetes_diagnosed": diabetes_code, "insulin_use": YES_NO_UNKNOWN[insulin_label],
                "diabetes_pills": YES_NO_UNKNOWN[pills_label], "ever_smoked": YES_NO_UNKNOWN[ever_label],
                "current_smoker": current_code,
            }])[CKD_FEATURES]
            prediction = int(pipeline.predict(person)[0])
            probability = float(pipeline.predict_proba(person)[0, 1])
            c1, c2 = st.columns(2)
            c1.metric("Predicted label", "CKD label (1)" if prediction else "No CKD label (0)", border=True)
            c2.metric("Model probability of class 1", f"{probability:.1%}", border=True)
            if 0.4 <= probability <= 0.6:
                st.info("This is a borderline model output, so it should not be treated as a confident answer.")
            st.caption("Probability is a model output, not medical certainty.")
    with tab_batch:
        st.caption("CSV must contain the 13 approved feature columns. Leakage columns are ignored and never sent to the model.")
        uploaded = st.file_uploader("Upload CKD batch CSV", type=["csv"], key="ckd_batch_upload")
        if uploaded is not None:
            try:
                batch = pd.read_csv(uploaded)
                missing = [c for c in CKD_FEATURES if c not in batch.columns]
                if missing:
                    st.error(f"Missing required columns: {', '.join(missing)}")
                else:
                    ignored = [c for c in batch.columns if c in CKD_PROHIBITED]
                    if ignored:
                        st.warning(f"Ignored leakage/target columns: {', '.join(ignored)}")
                    features = batch[CKD_FEATURES].copy()
                    for column in ["age", "poverty_income_ratio", "bmi", "bp_systolic", "bp_diastolic"]:
                        features[column] = pd.to_numeric(features[column], errors="coerce")
                    output = features.copy()
                    output["predicted_ckd_present"] = pipeline.predict(features)
                    output["probability_class_1"] = pipeline.predict_proba(features)[:, 1]
                    st.dataframe(output, hide_index=True, height=350, width="stretch")
                    st.download_button("Download predictions", output.to_csv(index=False), "ckd_predictions.csv", "text/csv", width="stretch")
            except Exception as error:
                st.error(f"Could not run batch prediction: {error}")
else:
    model = st.session_state.get("trained_model")
    result = st.session_state.get("training_metrics")
    if model is None or result is None:
        st.warning("Train a model in Machine Learning first. The selected model will appear here automatically.")
    else:
        features = result["features"]
        st.caption(f"✓ Selected session model: {result['best_name']} · target: {result['target']}")
        st.caption("Upload a CSV containing these feature columns: " + ", ".join(features))
        uploaded = st.file_uploader("Upload session-model batch CSV", type=["csv"], key="session_prediction_upload")
        if uploaded is not None:
            try:
                batch = pd.read_csv(uploaded)
                missing = [c for c in features if c not in batch.columns]
                if missing:
                    st.error(f"Missing selected feature columns: {', '.join(missing)}")
                else:
                    output = batch.copy()
                    output["predicted_target"] = model.predict(batch[features])
                    output["probability_class_1"] = model.predict_proba(batch[features])[:, 1]
                    st.dataframe(output, hide_index=True, width="stretch")
                    st.download_button("Download session predictions", output.to_csv(index=False), "session_predictions.csv", "text/csv", width="stretch")
            except Exception as error:
                st.error(f"Could not run session-model prediction: {error}")
