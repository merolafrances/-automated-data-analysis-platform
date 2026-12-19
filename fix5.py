from pathlib import Path

def patch(path, pairs):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    n = 0
    for old, new in pairs:
        if new in s:
            continue
        if old in s:
            s = s.replace(old, new, 1)
            n += 1
        else:
            print("SKIP not found in " + path)
    p.write_text(s, encoding="utf-8")
    print(path + " patched " + str(n))

patch("core/report.py", [
(
"""from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)""",
"""from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)"""
),
(
"""    for caption, figure in figures or []:
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
        buffer.seek(0)
        story.append(Spacer(1, 14))
        story.append(Paragraph(caption, styles["Heading3"]))
        story.append(Image(buffer, width=16 * cm, height=9 * cm))""",
"""    for caption, figure in figures or []:
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
        buffer.seek(0)
        reader = ImageReader(buffer)
        iw, ih = reader.getSize()
        width = 16 * cm
        height = width * ih / iw
        if height > 11 * cm:
            height = 11 * cm
            width = height * iw / ih
        story.append(KeepTogether([
            Paragraph(caption, styles["Heading3"]),
            Image(buffer, width=width, height=height),
        ]))"""
),
])

patch("app.py", [
(
"""            if types["numeric"]:
                figures.append(("Distribution of the first numeric column",
                                charts.histogram(view, types["numeric"][0])))
            for col in loading.categorical_columns(view, max_unique=15)[:2]:
                figures.append((f"Most common values of {col}", charts.bar_chart(view, col, 10)))""",
"""            numeric_cols = [c for c in types["numeric"] if not str(c).lower().endswith("id")]
            if numeric_cols:
                figures.append((f"Distribution of {numeric_cols[0]}",
                                charts.histogram(view, numeric_cols[0])))
            for col in loading.categorical_columns(view, max_unique=15)[:4]:
                figures.append((f"Most common values of {col}", charts.bar_chart(view, col, 10)))
            if len(numeric_cols) >= 2:
                figures.append(("Correlation between numeric columns",
                                charts.correlation_heatmap(view, numeric_cols)))"""
),
])