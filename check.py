import io
from core import loading, cleaning

class Uploaded(io.BytesIO):
    def __init__(self, path):
        super().__init__(open(path, "rb").read())
        self.name = path

df = loading.load_dataframe(Uploaded("StackOverflow_Developer_Survey_2026_Dataset.xlsx"), "Student Dataset")
cols = ["YearsCode", "WorkExp", "ConvertedCompYearly", "Compensation"]

def u(d):
    return d["Compensation"].nunique()

print("start", u(df))
d = cleaning.strip_whitespace(df)
print("space", u(d))
d = cleaning.normalize_casing(d, loading.categorical_columns(d, max_unique=200))
print("case", u(d))
d, _ = cleaning.convert_numeric_like(d)
print("numeric", u(d))
d, _ = cleaning.drop_duplicates(d)
print("dupes", u(d))
d, c = cleaning.cap_outliers_iqr(d, cols)
print("cap", u(d), c)
d = cleaning.fix_negatives(d, cols)
print("neg", u(d))
d, _ = cleaning.handle_missing(d)
print("missing", u(d))
