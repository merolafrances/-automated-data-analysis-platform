"""Encoding and scaling. Returns new frames so the original stays readable."""

import pandas as pd
from sklearn.preprocessing import MinMaxScaler, StandardScaler


def label_encode(df, cols):
    """Map each category to an integer, keeping the original in a mapping table."""
    out = df.copy()
    mappings = {}
    for col in cols:
        if col not in out.columns:
            continue
        categories = out[col].astype(str).value_counts().index.tolist()
        mapping = {value: index + 1 for index, value in enumerate(categories)}
        out[col] = out[col].astype(str).map(mapping).fillna(0).astype(int)
        mappings[col] = mapping
    return out, mappings


def one_hot_encode(df, cols, max_categories=25):
    """One-hot the given columns, grouping rare categories into Other."""
    out = df.copy()
    for col in cols:
        if col not in out.columns:
            continue
        counts = out[col].astype(str).value_counts()
        keep = counts[counts >= 0.01 * len(out)].index.tolist()
        if len(keep) > max_categories:
            keep = counts.head(max_categories).index.tolist()
        values = out[col].astype(str).where(out[col].astype(str).isin(keep), "Other")
        dummies = pd.get_dummies(values, prefix=col, dtype=int)
        out = pd.concat([out.drop(columns=[col]), dummies], axis=1)
    return out


def scale(df, cols, method="standard"):
    """Scale the continuous columns. Method is 'standard' or 'minmax'."""
    out = df.copy()
    cols = [c for c in cols if c in out.columns]
    if not cols:
        return out
    scaler = StandardScaler() if method == "standard" else MinMaxScaler()
    out[cols] = scaler.fit_transform(out[cols])
    return out
