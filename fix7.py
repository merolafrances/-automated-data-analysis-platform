from pathlib import Path

p = Path("app.py")
s = p.read_text(encoding="utf-8")

old = '''            view = view[view[col].astype(str).isin(picked)]
    if len(view) != len(df):'''

new = '''            view = view[view[col].astype(str).isin(picked)]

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

    if len(view) != len(df):'''

if "Advanced filters" in s:
    print("already")
elif old in s:
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("done")
else:
    print("مش لاقي البلوك، ابعتلي اللي طبعه")