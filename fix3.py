from pathlib import Path

p = Path("core/cleaning.py")
s = p.read_text(encoding="utf-8")

CODE = r"""

AGE_BANDS = [
    (18, "Under 18 years old"),
    (25, "18-24 years old"),
    (35, "25-34 years old"),
    (45, "35-44 years old"),
    (55, "45-54 years old"),
    (65, "55-64 years old"),
]

AGE_SENTINELS = {"unknown", "not specified", "n/a", "na", "none", "nan", "-", ""}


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
"""

if "def normalize_age_bands" in s:
    print("already")
else:
    if "import re" not in s:
        s = s.replace("import pandas as pd", "import re\n\nimport pandas as pd", 1)
    i = s.index("def handle_missing(")
    j = s.index("    out = df.copy()", i)
    s = s[:j] + "    out = normalize_age_bands(out)\n" + s[j:]
    s = s.rstrip("\n") + "\n" + CODE
    p.write_text(s, encoding="utf-8")
    print("done")