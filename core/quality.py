"""Automatic data quality reporting."""

import pandas as pd


def quality_report(df):
    """One row per column: type, missing values, and distinct values."""
    rows = []
    for col in df.columns:
        s = df[col]
        rows.append({
            "column": col,
            "dtype": str(s.dtype),
            "non_null": int(s.notna().sum()),
            "missing": int(s.isna().sum()),
            "missing_%": round(float(s.isna().mean()) * 100, 2),
            "unique": int(s.nunique(dropna=True)),
        })
    return pd.DataFrame(rows)


def quality_checks(df):
    """A short pass/fail list that reads like a checklist."""
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})

    total_missing = int(df.isna().sum().sum())
    duplicates = int(df.duplicated().sum())
    add("Rows loaded", len(df) > 0, f"{len(df):,} rows")
    add("Columns loaded", df.shape[1] > 0, f"{df.shape[1]:,} columns")
    add("No missing values", total_missing == 0, f"{total_missing:,} missing cells")
    add("No duplicate rows", duplicates == 0, f"{duplicates:,} duplicate rows")
    add("Unique column names", df.columns.duplicated().sum() == 0,
        f"{int(df.columns.duplicated().sum())} repeated names")
    return pd.DataFrame(checks)


def dataset_summary(df):
    """A few headline numbers for the dashboard."""
    return {
        "rows": len(df),
        "columns": df.shape[1],
        "missing": int(df.isna().sum().sum()),
        "duplicates": int(df.duplicated().sum()),
        "memory_mb": round(df.memory_usage(deep=True).sum() / 1e6, 1),
        "numeric": len(df.select_dtypes(include="number").columns),
        "text": len(df.select_dtypes(include=["object", "string"]).columns),
    }
