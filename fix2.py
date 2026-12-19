from pathlib import Path

p = Path("app.py")
s = p.read_text(encoding="utf-8")
old = '    text_cols = loading.categorical_columns(view)\n    num_cols = types["numeric"]'
new = '    text_cols = loading.categorical_columns(view)\n    num_cols = sorted(set(types["numeric"]) | set(loading.numeric_like_columns(view)))'

if old in s:
    s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
    print("app.py fixed")
else:
    print("already fixed")