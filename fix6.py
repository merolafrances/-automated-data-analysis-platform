from pathlib import Path

p = Path("core/cleaning.py")
s = p.read_text(encoding="utf-8")
n = 0

old1 = 'AGE_SENTINELS = {"unknown", "not specified", "n/a", "na", "none", "nan", "-", ""}'
new1 = 'AGE_SENTINELS = {"unknown", "not specified", "n/a", "na", "none", "nan", "-", "-1", "-3", ""}'

if new1 in s:
    pass
elif old1 in s:
    s = s.replace(old1, new1, 1)
    n += 1
else:
    print("SKIP sentinels")

old2 = """        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        low, high = q1 - factor * iqr, q3 + factor * iqr"""
new2 = """        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        if pd.isna(iqr) or iqr == 0:
            counts[col] = 0
            out[col] = s
            continue
        low, high = q1 - factor * iqr, q3 + factor * iqr"""

if new2 in s:
    pass
elif old2 in s:
    s = s.replace(old2, new2, 1)
    n += 1
else:
    print("SKIP iqr")

p.write_text(s, encoding="utf-8")
print("done " + str(n))
