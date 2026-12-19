"""Automated Data Analysis & Visualization Platform.

Run with:  python -m streamlit run app.py
"""

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from core import charts, cleaning, eda, loading, preprocessing, quality, report

st.set_page_config(page_title="Automated Data Analysis Platform", layout="wide")

SECTIONS = [
    "Dashboard",
    "Data Explorer",
    "Data Cleaning",
    "Exploratory Analysis",
    "Visualization",
    "Preprocessing",
    "Export & Download",
]

st.session_state.setdefault("df", None)
st.session_state.setdefault("clean_log", [])
st.session_state.setdefault("source_name", "")

st.title("Automated Data Analysis & Visualization Platform")
st.caption("Upload any CSV or Excel file. The app analyses it without code changes.")

# ----------------------------------------------------------------- upload
with st.sidebar:
    st.header("Upload")
    uploaded = st.file_uploader("CSV or Excel file", type=["csv", "xlsx", "xls"])

    sheet = None
    if uploaded is not None:
        try:
            sheets = loading.list_sheets(uploaded)
        except Exception as exc:
            st.error(f"Could not read the workbook: {exc}")
            sheets = ["(csv)"]
        if len(sheets) > 1:
            sheet = st.selectbox("Worksheet", sheets)

    if uploaded is not None and st.button("Load dataset", type="primary"):
        try:
            frame = loading.load_dataframe(uploaded, sheet)
            st.session_state.df = frame
            st.session_state.clean_log = []
            st.session_state.source_name = uploaded.name
            st.success(f"Loaded {frame.shape[0]:,} rows and {frame.shape[1]} columns.")
        except Exception as exc:
            st.error(f"Could not load the file: {exc}")

df = st.session_state.df

if df is None:
    st.info("Upload a dataset from the sidebar and press Load dataset.")
    st.stop()

# ----------------------------------------------------------------- filters
with st.sidebar:
    st.header("Filters")
    filter_cols = loading.categorical_columns(df, max_unique=40)
    chosen = st.multiselect("Filter columns", filter_cols)
    view = df
    for col in chosen:
        options = sorted(df[col].dropna().astype(str).unique().tolist())
        picked = st.multiselect(col, options, default=[])
        if picked:
            view = view[view[col].astype(str).isin(picked)]

    with st.expander("Advanced filters"):
        ftypes = loading.column_types(view)
        fnum = ftypes["numeric"]
        ftext = ftypes["text"]

        if fnum:
            range_col = st.selectbox("Numeric range", ["(none)"] + fnum, key="flt_num")
            if range_col != "(none)":
                series = pd.to_numeric(view[range_col], errors="coerce").dropna()
                if len(series):
                    lo, hi = float(series.min()), float(series.max())
                    if lo < hi:
                        rng = st.slider(range_col, lo, hi, (lo, hi),
                                        key="flt_range_" + range_col)
                        vals = pd.to_numeric(view[range_col], errors="coerce")
                        view = view[vals.between(rng[0], rng[1])]

        if ftext:
            search_col = st.selectbox("Text contains", ["(none)"] + ftext, key="flt_txt")
            if search_col != "(none)":
                needle = st.text_input("Search for", key="flt_needle")
                if needle:
                    mask = view[search_col].astype(str).str.contains(
                        needle, case=False, na=False, regex=False)
                    view = view[mask]

    if len(view) != len(df):
        st.caption(f"Filtered to {len(view):,} of {len(df):,} rows")

    st.header("Section")
    section = st.radio("Go to", SECTIONS)

types = loading.column_types(view)
summary = quality.dataset_summary(view)

# ----------------------------------------------------------------- sections
if section == "Dashboard":
    st.subheader("Dashboard")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{summary['rows']:,}")
    c2.metric("Columns", f"{summary['columns']:,}")
    c3.metric("Numeric columns", summary["numeric"])
    c4.metric("Text columns", summary["text"])

    c5, c6, c7 = st.columns(3)
    c5.metric("Missing cells", f"{summary['missing']:,}")
    c6.metric("Duplicate rows", f"{summary['duplicates']:,}")
    c7.metric("Memory (MB)", summary["memory_mb"])

    st.write("")
    st.subheader("Automatic data quality report")
    checks = quality.quality_checks(view)
    st.dataframe(checks, use_container_width=True, hide_index=True)

    st.subheader("Column quality")
    st.dataframe(quality.quality_report(view), use_container_width=True, hide_index=True)

elif section == "Data Explorer":
    st.subheader("Data Explorer")

    st.write("**First 5 rows**")
    st.dataframe(view.head(), use_container_width=True)

    st.write("**Last 5 rows**")
    st.dataframe(view.tail(), use_container_width=True)

    st.write("**Detected column types**")
    st.dataframe(pd.DataFrame([
        {"type": "numeric", "count": len(types["numeric"]), "columns": ", ".join(types["numeric"])},
        {"type": "text", "count": len(types["text"]), "columns": ", ".join(types["text"])},
        {"type": "datetime", "count": len(types["datetime"]), "columns": ", ".join(types["datetime"])},
    ]), use_container_width=True, hide_index=True)

    near = loading.numeric_like_columns(view)
    if near:
        st.info("These text columns hold numbers and can be converted: " + ", ".join(near))

    if types["numeric"]:
        st.write("**Descriptive statistics**")
        st.dataframe(eda.describe_numeric(view), use_container_width=True)

elif section == "Data Cleaning":
    st.subheader("Data Cleaning")
    st.caption("Pick the operations you want, then press Apply. Nothing changes until you press it.")

    text_cols = loading.categorical_columns(view, max_unique=200)
    num_cols = sorted(set(types["numeric"]) | set(loading.numeric_like_columns(view)))

    with st.form("cleaning"):
        do_space = st.checkbox("Strip extra whitespace in text columns", value=True)
        do_case = st.checkbox("Normalize letter case in text columns", value=True)
        do_numeric = st.checkbox("Convert numeric-looking text to numbers", value=True)
        do_dupes = st.checkbox("Remove duplicate rows", value=True)
        do_outliers = st.checkbox("Cap outliers with the IQR method", value=False)
        do_negative = st.checkbox("Replace negative values with 0", value=False)
        do_missing = st.checkbox("Handle missing values with the documented rules", value=True)

        outlier_cols = st.multiselect("Columns for outlier capping", num_cols)
        negative_cols = st.multiselect("Columns for negative fixing", num_cols)
        submitted = st.form_submit_button("Apply", type="primary")

    if submitted:
        frame = view.copy()
        log = []
        try:
            if do_space:
                frame = cleaning.strip_whitespace(frame)
                log.append("Stripped extra whitespace in text columns.")
            if do_case:
                frame = cleaning.normalize_casing(frame, text_cols)
                log.append(f"Normalized casing in {len(text_cols)} text columns.")
            if do_numeric:
                frame, converted = cleaning.convert_numeric_like(frame)
                log.append(f"Converted {len(converted)} text columns to numbers: {', '.join(converted) or 'none'}")
            if do_dupes:
                frame, removed = cleaning.drop_duplicates(frame)
                log.append(f"Removed {removed:,} duplicate rows.")
            if do_outliers and outlier_cols:
                frame, counts = cleaning.cap_outliers_iqr(frame, outlier_cols)
                log.append("Capped outliers: " + ", ".join(f"{k} ({v})" for k, v in counts.items()))
            if do_negative and negative_cols:
                frame = cleaning.fix_negatives(frame, negative_cols)
                log.append(f"Replaced negative values in {len(negative_cols)} columns.")
            if do_missing:
                frame, missing_log = cleaning.handle_missing(frame)
                st.session_state.missing_log = missing_log
                log.append(f"Handled missing values in {len(missing_log)} columns.")
            st.session_state.df = frame
            st.session_state.clean_log = log
            df = frame
            view = frame
            st.success("Cleaning applied.")
        except Exception as exc:
            st.error(f"Cleaning stopped: {exc}")

    if st.session_state.clean_log:
        st.write("**What happened**")
        for line in st.session_state.clean_log:
            st.write(f"- {line}")

    if st.session_state.get("missing_log") is not None:
        st.write("**Missing value decisions**")
        st.dataframe(st.session_state.missing_log, use_container_width=True, hide_index=True)

    table = cleaning.missing_table(view)
    st.write("**Columns that still have missing values**")
    if table.empty:
        st.write("None.")
    else:
        st.dataframe(table, use_container_width=True)

elif section == "Exploratory Analysis":
    st.subheader("Exploratory Analysis")

    if types["numeric"]:
        st.write("**Descriptive statistics**")
        st.dataframe(eda.describe_numeric(view), use_container_width=True)

    all_cols = view.columns.tolist()

    st.write("**Frequency distribution**")
    col = st.selectbox("Column", all_cols, key="freq_col")
    top = st.slider("How many values", 5, 50, 15, key="freq_top")
    st.dataframe(eda.frequency_table(view, col, top), use_container_width=True, hide_index=True)

    st.write("**Group by and aggregate**")
    g1, g2, g3 = st.columns(3)
    group_col = g1.selectbox("Group by", all_cols, key="grp")
    value_col = g2.selectbox("Value column", types["numeric"] or all_cols, key="val")
    how = g3.selectbox("Aggregation", ["mean", "median", "sum", "count", "min", "max"])
    flag = f"{value_col}_was_missing"
    if flag in view.columns:
        exclude = st.checkbox("Exclude rows where this value was imputed", value=True)
        data = view[~view[flag].astype(bool)] if exclude else view
        st.caption(f"Using {len(data):,} of {len(view):,} rows")
    else:
        data = view

    if st.button("Compute"):
        try:
            st.dataframe(eda.group_aggregate(data, group_col, value_col, how),
                         use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(f"Could not aggregate: {exc}")

    if len(types["numeric"]) >= 2:
        st.write("**Correlation matrix**")
        st.dataframe(eda.correlation_matrix(view), use_container_width=True)

elif section == "Visualization":
    st.subheader("Visualization")

    flag_cols = [c for c in view.columns if c.endswith("_was_missing")]
    if flag_cols:
        if st.checkbox("Exclude rows where a value was imputed", value=False):
            mask = ~view[flag_cols].astype(bool).any(axis=1)
            view = view[mask]
            st.caption(f"Using {len(view):,} rows that answered everything")

    all_cols = view.columns.tolist()
    num_cols = sorted(set(types["numeric"]) | set(loading.numeric_like_columns(view)))

    chart_type = st.selectbox("Chart type", [
        "Histogram", "Bar chart", "Pie chart", "Box plot", "Scatter plot",
        "Line chart", "Correlation heatmap",
    ])

    figure = None
    try:
        if chart_type == "Histogram":
            col = st.selectbox("Column", num_cols or all_cols, key="h")
            bins = st.slider("Bins", 5, 100, 30)
            figure = charts.histogram(view, col, bins)
        elif chart_type == "Bar chart":
            col = st.selectbox("Column", all_cols, key="b")
            top = st.slider("Top values", 3, 30, 15)
            horizontal = st.checkbox("Horizontal bars", value=True)
            figure = charts.bar_chart(view, col, top, horizontal)
        elif chart_type == "Pie chart":
            col = st.selectbox("Column", all_cols, key="p")
            top = st.slider("Categories", 3, 12, 8)
            figure = charts.pie_chart(view, col, top)
        elif chart_type == "Box plot":
            col = st.selectbox("Value column", num_cols or all_cols, key="bx")
            group = st.selectbox("Group by (optional)", ["(none)"] + all_cols, key="bxg")
            figure = charts.box_plot(view, col, None if group == "(none)" else group)
        elif chart_type == "Scatter plot":
            x = st.selectbox("X axis", num_cols or all_cols, key="sx")
            y = st.selectbox("Y axis", num_cols or all_cols, key="sy")
            figure = charts.scatter(view, x, y)
        elif chart_type == "Line chart":
            x = st.selectbox("X axis", all_cols, key="lx")
            y = st.selectbox("Y axis", num_cols or all_cols, key="ly")
            figure = charts.line_chart(view, x, y)
        else:
            picked = st.multiselect("Columns", num_cols, default=num_cols[:6])
            if len(picked) >= 2:
                figure = charts.correlation_heatmap(view, picked)
            else:
                st.info("Pick at least two numeric columns.")
    except Exception as exc:
        st.error(f"Could not draw the chart: {exc}")

    if figure is not None:
        st.pyplot(figure)
        buffer = Path(tempfile.gettempdir()) / "chart.png"
        figure.savefig(buffer, dpi=130, bbox_inches="tight")
        st.download_button("Download this chart as PNG", buffer.read_bytes(),
                           file_name="chart.png", mime="image/png")

elif section == "Preprocessing":
    st.subheader("Data Preprocessing")
    st.caption("The text frame stays as it is. Preprocessing works on a numeric copy.")

    num_cols = sorted(set(types["numeric"]) | set(loading.numeric_like_columns(view)))
    cat_cols = loading.categorical_columns(view, max_unique=5000)

    with st.form("prep"):
        label_cols = st.multiselect("Columns for label encoding", cat_cols)
        hot_cols = st.multiselect("Columns for one-hot encoding", cat_cols)
        scale_cols = st.multiselect("Continuous columns to scale", num_cols)
        method = st.radio("Scaling method", ["standard", "minmax"], horizontal=True)
        run = st.form_submit_button("Run preprocessing", type="primary")

    if run:
        try:
            frame = view.copy()
            if label_cols:
                frame, mappings = preprocessing.label_encode(frame, label_cols)
                st.write(f"Label encoded: {', '.join(label_cols)}")
            if hot_cols:
                frame = preprocessing.one_hot_encode(frame, hot_cols)
                st.write(f"One-hot encoded: {', '.join(hot_cols)}")
            if scale_cols:
                frame = preprocessing.scale(frame, scale_cols, method)
                st.write(f"Scaled with {method} scaler: {', '.join(scale_cols)}")
            st.session_state.prepared = frame
            st.success(f"Prepared frame: {frame.shape[0]:,} rows and {frame.shape[1]} columns.")
            st.dataframe(frame.head(20), use_container_width=True)
        except Exception as exc:
            st.error(f"Preprocessing stopped: {exc}")

elif section == "Export & Download":
    st.subheader("Export & Download")

    csv_bytes = view.to_csv(index=False).encode("utf-8")
    st.download_button("Download cleaned data as CSV", csv_bytes,
                       file_name="cleaned_data.csv", mime="text/csv")

    excel_buffer = Path(tempfile.gettempdir()) / "cleaned_data.xlsx"
    try:
        view.to_excel(excel_buffer, index=False)
        st.download_button("Download cleaned data as Excel", excel_buffer.read_bytes(),
                           file_name="cleaned_data.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as exc:
        st.warning(f"Excel export needs openpyxl: {exc}")

    st.write("**PDF analysis report**")
    if st.button("Build the PDF report"):
        try:
            target = Path(tempfile.gettempdir()) / "analysis_report.pdf"
            summary_rows = [(key.replace("_", " ").title(), value) for key, value in summary.items()]
            figures = []
            numeric_cols = [c for c in types["numeric"] if not str(c).lower().endswith("id")]
            if numeric_cols:
                figures.append((f"Distribution of {numeric_cols[0]}",
                                charts.histogram(view, numeric_cols[0])))
            for col in loading.categorical_columns(view, max_unique=15)[:4]:
                figures.append((f"Most common values of {col}", charts.bar_chart(view, col, 10)))
            if len(numeric_cols) >= 2:
                figures.append(("Correlation between numeric columns",
                                charts.correlation_heatmap(view, numeric_cols)))
            report.build_pdf(
                target,
                title="Automated Data Analysis Report",
                summary_rows=summary_rows,
                quality_df=quality.quality_report(view),
                checks_df=quality.quality_checks(view),
                figures=figures,
                notes=f"Source file: {st.session_state.source_name}",
            )
            st.success("Report ready.")
            st.download_button("Download the PDF report", target.read_bytes(),
                               file_name="analysis_report.pdf", mime="application/pdf")
        except Exception as exc:
            st.error(f"Could not build the report: {exc}")
