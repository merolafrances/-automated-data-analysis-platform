"""Loading datasets and detecting column types."""

import pandas as pd


def list_sheets(file):
    """Return the sheet names of an uploaded file."""
    if file.name.lower().endswith((".xlsx", ".xls")):
        return pd.ExcelFile(file).sheet_names
    return ["(csv)"]


def _read_csv(file, encoding):
    """Read one CSV, retrying with a tolerant parser when lines are broken."""
    file.seek(0)
    try:
        return pd.read_csv(file, encoding=encoding)
    except pd.errors.ParserError:
        file.seek(0)
        df = pd.read_csv(
            file,
            encoding=encoding,
            engine="python",
            sep=None,
            on_bad_lines="skip",
        )
        if df.empty:
            raise ValueError("The CSV file has no readable rows.")
        return df


def load_dataframe(file, sheet=None):
    """Load a CSV or Excel file into a DataFrame."""
    name = file.name.lower()
    if name.endswith(".csv"):
        last_error = None
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                return _read_csv(file, encoding)
            except UnicodeDecodeError as exc:
                last_error = exc
        raise ValueError(f"Could not read the CSV file: {last_error}")
    file.seek(0)
    return pd.read_excel(file, sheet_name=sheet if sheet else 0)


def column_types(df):
    """Split the columns into numeric, text and datetime."""
    return {
        "numeric": df.select_dtypes(include="number").columns.tolist(),
        "text": df.select_dtypes(include=["object", "string"]).columns.tolist(),
        "datetime": [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])],
    }


def numeric_like_columns(df, threshold=0.9):
    """Text columns whose values are really numbers, such as '50,000'."""
    found = []
    for col in df.select_dtypes(include=["object", "string"]).columns:
        values = df[col].dropna().astype(str).str.strip()
        if values.empty:
            continue
        cleaned = values.str.replace(r"[,$€£¥₹\s]", "", regex=True)
        if pd.to_numeric(cleaned, errors="coerce").notna().mean() >= threshold:
            found.append(col)
    return found


def categorical_columns(df, max_unique=50):
    """Text columns with few enough distinct values to treat as categories."""
    out = []
    for col in df.select_dtypes(include=["object", "string"]).columns:
        if df[col].nunique(dropna=True) <= max_unique:
            out.append(col)
    return out