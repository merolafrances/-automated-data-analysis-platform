"""Cleaning operations. Every function returns a new DataFrame."""

import re

import pandas as pd

NUMERIC_CLEAN = r"[,$€£¥₹\s]"
SENTINELS = {"unknown", "not specified", "n/a", "na", "none", "nan", "-", ""}

# Values that mean "not answered" rather than a real category.
SENTINELS = {"unknown", "not specified", "n/a", "na", "none", "nan", "-", ""}


def strip_whitespace(df):
    out = df.copy()
    for col in out.select_dtypes(include=["object", "string"]).columns:
        values = out[col].dropna().astype(str)
        if values.empty:
            continue
        out.loc[values.index, col] = values.str.strip().str.replace(r"\s+", " ", regex=True)
    return out


def normalize_casing(df, cols):
    """Keep the most common spelling per lowercase form, map every variant to it."""
    out = df.copy()
    for col in cols:
        if col not in out.columns:
            continue
        mask = out[col].notna()
        s = out[col][mask].astype(str)
        if s.empty:
            continue
        canon = s.groupby(s.str.lower()).agg(lambda x: x.value_counts().index[0])
        out.loc[mask, col] = s.str.lower().map(canon)
    return out


def convert_numeric_like(df, threshold=0.9):
    """Turn text columns that are really numbers into numeric columns."""
    out = df.copy()
    converted = []
    for col in out.select_dtypes(include=["object", "string"]).columns:
        values = out[col].dropna().astype(str).str.strip()
        if values.empty:
            continue
        cleaned = values.str.replace(NUMERIC_CLEAN, "", regex=True)
        real_values = cleaned[~cleaned.str.lower().isin(SENTINELS)]
        if real_values.empty:
            continue
        if pd.to_numeric(real_values, errors="coerce").notna().mean() >= threshold:
            out[col] = pd.to_numeric(
                out[col].astype(str).str.replace(NUMERIC_CLEAN, "", regex=True),
                errors="coerce",
            )
            converted.append(col)
    return out, converted


def drop_duplicates(df, id_column=None):
    out = df.copy()
    before = len(out)
    out = out.drop_duplicates()
    if id_column and id_column in out.columns:
        out = out.drop_duplicates(subset=[id_column], keep="first")
    return out.reset_index(drop=True), before - len(out)


def cap_outliers_iqr(df, cols, factor=1.5):
    """Clip values outside Q1 - k*IQR and Q3 + k*IQR. Returns the counts per column."""
    out = df.copy()
    counts = {}
    for col in cols:
        if col not in out.columns:
            continue
        s = pd.to_numeric(out[col], errors="coerce")
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        if pd.isna(iqr) or iqr == 0:
            counts[col] = 0
            out[col] = s
            continue
        low, high = q1 - factor * iqr, q3 + factor * iqr
        counts[col] = int(((s < low) | (s > high)).sum())
        out[col] = s.clip(low, high)
    return out, counts


def fix_negatives(df, cols):
    out = df.copy()
    for col in cols:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").clip(lower=0)
    return out


def handle_missing(df, low=5.0, high=30.0, max_categories=25):
    """One documented rule per column, chosen by its missing share.

    below low%      drop the rows
    low% to high%   numeric: median | text with few categories: mode
    low% to high%   text with many categories: Unknown
    above high%     text: Unknown | numeric: median + a <col>_was_missing flag
    """
    out = df.copy()
    out = normalize_age_bands(out)
    log = []
    pct = out.isna().mean() * 100

    low_cols = [c for c in out.columns if 0 < pct[c] < low]
    if low_cols:
        before = len(out)
        out = out.dropna(subset=low_cols).reset_index(drop=True)
        log.append({"column": ", ".join(low_cols), "action": "drop rows",
                    "detail": f"{before - len(out):,} rows removed"})

    for col in [c for c in out.columns if 0 < pct[c]]:
        if out[col].notna().all():
            continue
        n = int(out[col].isna().sum())
        if pd.api.types.is_numeric_dtype(out[col]):
            median = out[col].median()
            if pct[col] > high:
                out[f"{col}_was_missing"] = out[col].isna()
                action = "median + flag"
            else:
                action = "median"
            out[col] = out[col].fillna(0 if pd.isna(median) else median)
            log.append({"column": col, "action": action, "detail": f"{n:,} filled"})
        else:
            modes = out[col].mode()
            if pct[col] <= high and len(modes) and out[col].nunique() <= max_categories:
                out[col] = out[col].fillna(modes[0])
                action = "mode"
            else:
                out[col] = out[col].fillna("Unknown")
                action = "Unknown"
            log.append({"column": col, "action": action, "detail": f"{n:,} filled"})
    return out, pd.DataFrame(log)


def missing_table(df):
    table = pd.DataFrame({
        "missing": df.isna().sum(),
        "missing_%": (df.isna().mean() * 100).round(2),
    })
    table = table[table["missing"] > 0].sort_values("missing_%", ascending=False)
    return table


AGE_BANDS = [
    (18, "Under 18 years old"),
    (25, "18-24 years old"),
    (35, "25-34 years old"),
    (45, "35-44 years old"),
    (55, "45-54 years old"),
    (65, "55-64 years old"),
]

AGE_SENTINELS = {"unknown", "not specified", "n/a", "na", "none", "nan", "-", "-1", "-3", ""}


def normalize_age_bands(df, col="Age"):
    if col not in df.columns:
        return df
    out = df.copy()

    def to_band(value):
        if pd.isna(value):
            return value
        text = str(value).strip()
        if text.lower() in AGE_SENTINELS:
            return "Unknown"
        if re.fullmatch(r"\d+(\.0+)?", text):
            age = int(float(text))
            for limit, label in AGE_BANDS:
                if age < limit:
                    return label
            return "65 years or older"
        return text

    out[col] = out[col].map(to_band)
    return out
