from pathlib import Path


def patch(path, replacements):
    file = Path(path)
    text = file.read_text(encoding="utf-8")
    for old, new in replacements:
        if old not in text:
            print("  not found in " + path + ": " + old.splitlines()[0][:60])
            continue
        text = text.replace(old, new)
    file.write_text(text, encoding="utf-8")
    print("  patched " + path)


patch("app.py", [
    ("        options = sorted(df[col].astype(str).unique().tolist())",
     "        options = sorted(df[col].dropna().astype(str).unique().tolist())"),
])

patch("core/cleaning.py", [
    ("""        s = out[col].astype(str)
        canon = s.groupby(s.str.lower()).agg(lambda x: x.value_counts().index[0])
        out[col] = s.str.lower().map(canon)""",
     """        mask = out[col].notna()
        s = out[col][mask].astype(str)
        if s.empty:
            continue
        canon = s.groupby(s.str.lower()).agg(lambda x: x.value_counts().index[0])
        out.loc[mask, col] = s.str.lower().map(canon)"""),
])

patch("core/charts.py", [
    ("""def histogram(df, col, bins=30):
    fig, ax = plt.subplots()
    ax.hist(df[col].dropna(), bins=bins, color="#4C72B0")""",
     """def histogram(df, col, bins=30):
    values = pd.to_numeric(df[col], errors="coerce").dropna()
    fig, ax = plt.subplots()
    ax.hist(values, bins=bins, color="#4C72B0")"""),
    ("""    counts = df[col].astype(str).value_counts().head(top)""",
     """    counts = df[col].dropna().astype(str).value_counts().head(top)"""),
    ("""    counts = df[col].astype(str).value_counts()""",
     """    counts = df[col].dropna().astype(str).value_counts()"""),
    ("""    fig, ax = plt.subplots(figsize=(10, 5))
    if group_col:
        groups = df[group_col].astype(str).value_counts().head(8).index
        data = [df.loc[df[group_col].astype(str) == g, col].dropna().values for g in groups]""",
     """    values = pd.to_numeric(df[col], errors="coerce")
    fig, ax = plt.subplots(figsize=(10, 5))
    if group_col:
        series = df[group_col].astype("string").fillna("(missing)")
        groups = series.value_counts().head(8).index
        data = [values[series == g].dropna().values for g in groups]"""),
    ("""        ax.boxplot(df[col].dropna(), vert=False, patch_artist=True, widths=0.5,""",
     """        ax.boxplot(values.dropna(), vert=False, patch_artist=True, widths=0.5,"""),
    ("""    data = df[[x, y]].dropna()""",
     """    data = df[[x, y]].apply(pd.to_numeric, errors="coerce").dropna()"""),
])

print("all done")