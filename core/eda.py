"""Descriptive statistics and simple aggregations."""

import pandas as pd


def describe_numeric(df, cols=None):
    cols = cols or df.select_dtypes(include="number").columns.tolist()
    if not cols:
        return pd.DataFrame()
    table = df[cols].describe().T.round(3)
    table["median"] = [df[c].median() for c in cols]
    table["mode"] = [df[c].mode().iloc[0] if not df[c].mode().empty else None for c in cols]
    return table.round(3)


def frequency_table(df, col, top=20):
    counts = df[col].value_counts(dropna=False).head(top)
    table = pd.DataFrame({col: counts.index, "count": counts.values})
    table["percent"] = (table["count"] / len(df) * 100).round(2)
    return table


def group_aggregate(df, group_col, value_col, how="mean"):
    grouped = df.groupby(group_col)[value_col].agg(how)
    table = grouped.reset_index().sort_values(value_col, ascending=False)
    return table.round(3)


def correlation_matrix(df, cols=None):
    cols = cols or df.select_dtypes(include="number").columns.tolist()
    if len(cols) < 2:
        return pd.DataFrame()
    return df[cols].apply(pd.to_numeric, errors="coerce").corr().round(3)