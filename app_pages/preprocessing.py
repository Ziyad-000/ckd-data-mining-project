import streamlit as st

from app_utils import (
    CKD_FEATURES, CKD_PROHIBITED, CKD_TARGET, binary_target,
    default_preprocessing_config, is_ckd_example, sensible_features, suggest_target,
)

st.title("Preprocessing")
frame = st.session_state.get("current_frame")
if frame is None:
    st.info("Load a dataset first.", icon=":material/info:")
    st.stop()

source = st.session_state.get("data_source_name")
ckd_mode = is_ckd_example(source)
config = st.session_state.get("preprocessing_config") or default_preprocessing_config(frame, source)

if ckd_mode:
    st.caption("✓ CKD example setup is fixed. You do not need to choose the target or features.")
    target, features = CKD_TARGET, [c for c in CKD_FEATURES if c in frame.columns]
    c1, c2 = st.columns(2)
    c1.metric("Target", "ckd_present", border=True)
    c2.metric("Approved model features", len(features), border=True)
    st.write("**Features used:** " + ", ".join(features))
    with st.expander("Columns never allowed in CKD training"):
        st.write(", ".join(sorted(CKD_PROHIBITED)))
        st.caption("These are identifiers, the target/stage, or diagnostic measurements/components that could leak the answer. BUN is also excluded from the primary model.")
else:
    st.caption("Generic dataset: choose the outcome to predict. A likely binary target and sensible features are preselected.")
    binary_options = [c for c in frame.columns if frame[c].dropna().nunique() == 2]
    if not binary_options:
        st.error("No binary target column was found. This app trains binary classifiers; upload data with a two-class outcome.")
        st.stop()
    suggested = config.get("target") if config.get("target") in binary_options else suggest_target(frame)
    target = st.selectbox("Target column (outcome)", binary_options, index=binary_options.index(suggested), key="pre_target")
    candidates = sensible_features(frame, target, False)
    previous = [c for c in config.get("features", []) if c in candidates] if config.get("target") == target else candidates
    features = st.multiselect("Training features", candidates, default=previous, key=f"pre_features_{target}")
    st.caption("ID-like, constant, and very high-cardinality columns are hidden by default.")

st.subheader("How missing values and categories are handled")
st.caption("These steps are fitted inside the Pipeline on training data only, so test data cannot leak into preprocessing.")
if ckd_mode:
    # Fixed, defensible project settings - nothing for the user to guess.
    numeric_fill, categorical_fill, scaling, encoding = "median", "Unknown", "StandardScaler", "One-Hot"
    test_size, random_state = 0.2, 42
    rows = [
        ("Numeric missing values", "Median (learned from training data only)"),
        ("Categorical / structural missing", "'Unknown / not applicable' kept as its own category"),
        ("Categorical encoding", "One-Hot (coded answers are categories, not measurements)"),
        ("Scaling", "StandardScaler for Logistic Regression, KNN and Soft Voting only; trees do not need it"),
        ("Train / test split", "80% / 20%, stratified so both parts keep about 43.2% CKD label"),
        ("Random state", "42 - a fixed seed so the split is reproducible, not a magic number"),
    ]
    for label, value in rows:
        c1, c2 = st.columns([1, 2])
        c1.write(f"**{label}**")
        c2.write(value)
    st.caption("Structural missingness is not solved by log transform. Log scale is only a display choice for skewed measurements in Visualization.")
else:
    c1, c2 = st.columns(2)
    with c1:
        numeric_fill = st.segmented_control("Numeric missing values", ["median", "mean"], default=config.get("numeric_fill", "median"))
        scaling = st.segmented_control("Scaling for Logistic Regression, KNN and Soft Voting", ["StandardScaler", "MinMaxScaler", "None"], default=config.get("scaling", "StandardScaler"))
    with c2:
        categorical_fill = st.segmented_control("Categorical missing values", ["Unknown", "Most frequent"], default=config.get("categorical_fill", "Unknown"))
        encoding = st.segmented_control("Categorical encoding", ["One-Hot", "Label (documented)"], default=config.get("encoding", "One-Hot"))
    c1, c2 = st.columns(2)
    with c1:
        test_size = st.slider("Test proportion (%)", 10, 40, int(config.get("test_size", 0.2) * 100), 5) / 100
    with c2:
        random_state = st.number_input("Random state (reproducibility seed)", 0, 9999, int(config.get("random_state", 42)))

if target in frame.columns:
    y, message = binary_target(frame, target)
    if y is None:
        st.error(message)
    else:
        st.caption(f"✓ {message}")
        counts = y.value_counts().sort_index()
        st.caption(f"Class counts: 0 = {counts.get(0, 0):,} rows, 1 = {counts.get(1, 0):,} rows. Stratified split keeps these proportions similar in train and test.")

new_config = {
    "target": target, "features": features, "numeric_fill": numeric_fill,
    "categorical_fill": categorical_fill, "scaling": scaling, "encoding": encoding,
    "test_size": test_size, "random_state": int(random_state), "ckd_mode": ckd_mode,
}
if new_config != config:
    st.session_state.trained_model = None
    st.session_state.training_metrics = None
st.session_state.preprocessing_config = new_config
if not features:
    st.warning("Choose at least one feature before training.")
else:
    st.info("Next: open Machine Learning to compare models, including Soft Voting.")
