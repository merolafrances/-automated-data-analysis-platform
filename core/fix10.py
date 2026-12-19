
from pathlib import Path

p = Path("core/eda.py")
s = p.read_text(encoding="utf-8")

old = 'return df[cols].describe().T.round(3)'
new = 'table = df[cols].describe().T.round(3)\n    table["median"] = [df[c].median() for c in cols]\n    table["mode"] = [df[c].mode().iloc[0] if not df[c].mode().empty else None for c in cols]\n    return table.round(3)'

if 'table["mode"]' in s:
    print("already")
elif old in s:
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("done")
else:
    print("NOT FOUND")
