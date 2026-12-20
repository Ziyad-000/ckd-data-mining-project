import streamlit as st

from app_utils import (
    analysis_categorical_columns, analysis_numeric_columns, build_chart,
    format_number, is_ckd_example, skew_summary,
)

st.title("Visualization")
st.caption("Readable dark-theme charts. Coded survey answers are shown with human labels, not raw codes.")
frame = st.session_state.get("current_frame")
if frame is None:
    st.info("Load a dataset first from Data Explorer.", icon=":material/info:")
    st.stop()

ckd_mode = is_ckd_example(st.session_state.get("data_source_name"))
numeric = analysis_numeric_columns(frame, ckd_mode)
categorical = analysis_categorical_columns(frame, ckd_mode)
chart_type = st.segmented_control(
    "Chart type",
    ["Histogram", "Bar", "Box", "Scatter", "Line", "Count", "Correlation"],
    default="Histogram", key="viz_chart_type",
)

x = y = None
log_scale = False
try:
    if chart_type == "Correlation":
        st.caption("Uses numeric measurements only. IDs, coded categories and the CKD target are excluded. Values range from -1 to 1; correlation is not causation.")
    elif chart_type in {"Histogram", "Box"}:
        if not numeric:
            st.warning("This chart needs a numeric measurement column.")
            st.stop()
        default = numeric.index("age") if "age" in numeric else 0
        x = st.selectbox("Numeric measurement", numeric, index=default, key="viz_numeric")
        info = skew_summary(frame[x])
        highly_skewed = abs(info["skew"]) > 2 and info["min"] >= 0
        box_log_blocked = chart_type == "Box" and info["min"] <= 0
        log_scale = st.toggle(
            "Log scale (for highly skewed values)", value=highly_skewed and not box_log_blocked,
            key=f"viz_log_{chart_type}_{x}", disabled=box_log_blocked,
            help="Compresses very large values so the shape is readable. It changes only the display, not the data, and does not fix missing values.",
        )
        if box_log_blocked and highly_skewed:
            st.caption("Log axis is unavailable for this Box plot because the column contains zero or negative values, which a log axis cannot show. Use the Histogram log1p view instead.")
        st.caption(
            f"n={info['count']:,} · median {format_number(info['median'])} · mean {format_number(info['mean'])} · "
            f"max {format_number(info['max'])} · skewness {info['skew']:.2f}."
            + (" Highly skewed: log scale is recommended." if highly_skewed and not box_log_blocked else "")
        )
    elif chart_type in {"Bar", "Count"}:
        options = categorical or frame.columns.tolist()
        default_name = "ethnicity" if "ethnicity" in options else ("workclass" if "workclass" in options else options[0])
        x = st.selectbox("Category column", options, index=options.index(default_name), key="viz_category")
        if chart_type == "Bar":
            if not numeric:
                st.warning("Bar needs a numeric measurement column.")
                st.stop()
            default_y = "age" if "age" in numeric else numeric[0]
            y = st.selectbox("Numeric measurement (mean)", numeric, index=numeric.index(default_y), key="viz_bar_y")
            st.caption("Bars show the mean of the numeric measurement in each category, sorted high to low. The 20 highest categories are shown.")
        else:
            st.caption("Bars show counts; labels on top show the share of all rows. The 20 most frequent values are shown, the rest are grouped as Other.")
        if ckd_mode and x in {"insulin_use", "diabetes_pills", "current_smoker"}:
            st.info("This question only applies to a subgroup, so many values are 'Not applicable / missing'. That is structural missingness, not a value to log-transform.")
    elif chart_type in {"Scatter", "Line"}:
        if not numeric:
            st.warning("This chart needs at least one numeric measurement for Y.")
            st.stop()
        c1, c2 = st.columns(2)
        with c1:
            x_options = numeric + [c for c in categorical if c not in numeric]
            default_x = "age" if "age" in x_options else x_options[0]
            x = st.selectbox("X axis", x_options, index=x_options.index(default_x), key="viz_x")
        with c2:
            default_y = "bmi" if "bmi" in numeric else ("hours_per_week" if "hours_per_week" in numeric else numeric[0])
            y = st.selectbox("Y axis (numeric measurement)", numeric, index=numeric.index(default_y), key="viz_y")
        info = skew_summary(frame[y])
        highly_skewed = abs(info["skew"]) > 2 and info["min"] > 0
        log_scale = st.toggle(
            "Log scale for Y (for highly skewed values)", value=highly_skewed,
            key=f"viz_log_{chart_type}_{y}",
            help="Display only. It does not change the data or fix missing values.",
        )
        if chart_type == "Line":
            st.caption("Y is averaged for each X value. Numeric X is sorted by X; categorical X is sorted by mean Y and does not imply a time trend. Never raw row order.")
        else:
            st.caption("Large datasets are sampled to at most 5,000 points for readability; the sample uses a fixed seed. Categorical X shows the 20 most frequent categories.")

    fig = build_chart(frame, chart_type, x, y, log_scale=log_scale, ckd_mode=ckd_mode)
    st.plotly_chart(fig, width="stretch")
    st.session_state.last_chart_html = fig.to_html(full_html=True, include_plotlyjs="cdn")
    st.download_button("Download this chart (HTML)", st.session_state.last_chart_html, "chart.html", "text/html")
except Exception as error:
    st.error(f"Could not draw this chart: {error}")
    st.caption("Try another column. Constant, empty, or unsuitable columns cannot form every chart type.")
